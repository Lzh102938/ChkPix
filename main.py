#!/usr/bin/env python3
"""
PNG到CHK转换器 - 主程序入口
完全复刻C++版本的图像处理逻辑，提供现代化GUI界面
"""

import sys
import os
import logging
from pathlib import Path

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def setup_logging():
    """设置日志系统"""
    # 创建日志目录
    log_dir = Path.home() / '.png2chk' / 'logs'
    log_dir.mkdir(parents=True, exist_ok=True)
    
    # 设置日志格式
    log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    
    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format=log_format,
        handlers=[
            # 文件日志
            logging.FileHandler(
                log_dir / 'png2chk.log',
                encoding='utf-8'
            ),
            # 控制台日志
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    # 设置第三方库的日志级别
    logging.getLogger('PIL').setLevel(logging.WARNING)
    logging.getLogger('sklearn').setLevel(logging.WARNING)
    
    return logging.getLogger(__name__)

def check_dependencies():
    """检查依赖库"""
    required_packages = [
        ('PyQt6', 'PyQt6'),
        ('PIL', 'Pillow'),
        ('numpy', 'numpy'),
        ('sklearn', 'scikit-learn')
    ]
    
    missing_packages = []
    
    for package_name, pip_name in required_packages:
        try:
            __import__(package_name)
        except ImportError:
            missing_packages.append(pip_name)
    
    if missing_packages:
        print("缺少必要的依赖包:")
        for package in missing_packages:
            print(f"  - {package}")
        print("\n请使用以下命令安装:")
        print(f"pip install {' '.join(missing_packages)}")
        return False
    
    return True

def enable_jit_if_available():
    """如果可用则启用JIT编译"""
    try:
        from numba import jit
        # JIT编译可用，将在相关函数中使用
        os.environ['NUMBA_DISABLE_JIT'] = '0'
        print("Numba JIT编译已启用")
        return True
    except ImportError:
        # Numba不可用，禁用JIT
        os.environ['NUMBA_DISABLE_JIT'] = '1'
        print("Numba JIT编译不可用，使用普通模式")
        return False

def main():
    """主函数"""
    # 检查依赖
    if not check_dependencies():
        sys.exit(1)
    
    # 启用JIT编译（如果可用）
    jit_available = enable_jit_if_available()
    
    # 设置日志
    logger = setup_logging()
    logger.info("PNG到CHK转换器启动")
    logger.info(f"Numba JIT编译: {'可用' if jit_available else '不可用'}")
    
    try:
        # 导入GUI模块
        from gui.main_window import MainWindow
        from PyQt6.QtWidgets import QApplication
        
        # 创建应用程序
        app = QApplication(sys.argv)
        
        # 设置应用程序信息
        app.setApplicationName("PNG到CHK转换器")
        app.setApplicationVersion("1.0.0")
        app.setOrganizationName("PNG2CHK")
        
        # 设置应用程序样式
        app.setStyle('Fusion')
        
        # 创建主窗口
        window = MainWindow()
        window.show()
        
        logger.info("GUI界面已启动")
        
        # 运行应用程序
        exit_code = app.exec()
        
        logger.info(f"应用程序退出，代码: {exit_code}")
        sys.exit(exit_code)
        
    except Exception as e:
        logger.error(f"应用程序启动失败: {e}")
        print(f"错误: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()