"""
输入验证模块
提供各种输入验证和数据验证功能
"""

import os
import re
import logging
from typing import List, Optional, Tuple, Any, Callable
from pathlib import Path

logger = logging.getLogger(__name__)

class ValidationError(Exception):
    """验证错误异常类"""
    pass

class Validator:
    """验证器基类"""
    
    @staticmethod
    def validate_file_path(file_path: str, must_exist: bool = True, extensions: Optional[List[str]] = None) -> bool:
        """验证文件路径"""
        if not file_path or not isinstance(file_path, str):
            raise ValidationError("文件路径不能为空")
        
        if must_exist and not os.path.exists(file_path):
            raise ValidationError(f"文件不存在: {file_path}")
        
        if extensions:
            if not isinstance(extensions, list):
                raise ValidationError("扩展名参数必须是列表")
            
            file_ext = os.path.splitext(file_path)[1].lower()
            if file_ext not in [ext.lower() for ext in extensions]:
                raise ValidationError(f"不支持的文件格式: {file_ext}")
        
        return True
    
    @staticmethod
    def validate_directory_path(dir_path: str, must_exist: bool = True) -> bool:
        """验证目录路径"""
        if not dir_path or not isinstance(dir_path, str):
            raise ValidationError("目录路径不能为空")
        
        if must_exist and not os.path.exists(dir_path):
            raise ValidationError(f"目录不存在: {dir_path}")
        
        if not os.path.isdir(dir_path):
            raise ValidationError(f"路径不是目录: {dir_path}")
        
        return True
    
    @staticmethod
    def validate_image_size(width: int, height: int, max_width: int = 4096, max_height: int = 4096) -> bool:
        """验证图像尺寸"""
        if not isinstance(width, int) or not isinstance(height, int):
            raise ValidationError("图像尺寸必须是整数")
        
        if width <= 0 or height <= 0:
            raise ValidationError("图像尺寸必须大于0")
        
        if width > max_width or height > max_height:
            raise ValidationError(f"图像尺寸超出限制: {width}x{height} (最大: {max_width}x{max_height})")
        
        return True
    
    @staticmethod
    def validate_color_depth(mode: str) -> bool:
        """验证颜色深度"""
        supported_modes = ['1', 'L', 'P', 'RGB', 'RGBA', 'CMYK', 'YCbCr', 'LAB', 'HSV']
        if mode not in supported_modes:
            logger.warning(f"不常见的图像模式: {mode}")
        return True
    
    @staticmethod
    def validate_png_file(png_path: str) -> bool:
        """验证PNG文件"""
        Validator.validate_file_path(png_path, True, ['.png'])
        
        try:
            from PIL import Image
            with Image.open(png_path) as img:
                if img.format != 'PNG':
                    raise ValidationError("文件不是有效的PNG格式")
                
                # 检查是否有alpha通道
                if img.mode not in ['RGBA', 'LA']:
                    logger.warning(f"PNG文件没有alpha通道: {png_path}")
        
        except Exception as e:
            raise ValidationError(f"无效的PNG文件: {e}")
        
        return True
    
    @staticmethod
    def validate_output_path(output_path: str, overwrite: bool = False) -> bool:
        """验证输出路径"""
        if not output_path or not isinstance(output_path, str):
            raise ValidationError("输出路径不能为空")
        
        # 检查扩展名
        ext = os.path.splitext(output_path)[1].lower()
        if ext != '.chk':
            raise ValidationError("输出文件必须是.chk格式")
        
        # 检查是否已存在
        if os.path.exists(output_path) and not overwrite:
            raise ValidationError(f"输出文件已存在: {output_path}")
        
        # 检查目录是否可写
        output_dir = os.path.dirname(output_path)
        if output_dir and not os.path.exists(output_dir):
            try:
                os.makedirs(output_dir, exist_ok=True)
            except Exception as e:
                raise ValidationError(f"无法创建输出目录: {e}")
        
        return True
    
    @staticmethod
    def validate_conversion_params(
        use_clustering: bool,
        cluster_count: int,
        width: Optional[int] = None,
        height: Optional[int] = None
    ) -> bool:
        """验证转换参数"""
        if not isinstance(use_clustering, bool):
            raise ValidationError("聚类选项必须是布尔值")
        
        if not isinstance(cluster_count, int) or cluster_count < 2 or cluster_count > 16:
            raise ValidationError("聚类数量必须是2-16之间的整数")
        
        if width is not None and height is not None:
            Validator.validate_image_size(width, height)
        
        return True
    
    @staticmethod
    def sanitize_path(path: str) -> str:
        """清理路径字符串"""
        if not path or not isinstance(path, str):
            raise ValidationError("路径不能为空")
        
        # 移除非法字符
        illegal_chars = '<>:"|?*'
        for char in illegal_chars:
            path = path.replace(char, '')
        
        # 移除控制字符
        path = ''.join(char for char in path if ord(char) >= 32)
        
        return path.strip()
    
    @staticmethod
    def validate_and_sanitize_paths(input_path: str, output_path: str) -> Tuple[str, str]:
        """验证并清理路径"""
        # 验证输入路径
        Validator.validate_file_path(input_path, True)
        
        # 清理输出路径
        sanitized_output = Validator.sanitize_path(output_path)
        
        # 确保输出路径有正确的扩展名
        if not sanitized_output.endswith('.chk'):
            name, ext = os.path.splitext(sanitized_output)
            sanitized_output = name + '.chk'
        
        return input_path, sanitized_output
    
    @staticmethod
    def check_disk_space(path: str, required_bytes: int) -> bool:
        """检查磁盘空间是否足够"""
        try:
            import shutil
            total, used, free = shutil.disk_usage(os.path.dirname(path))
            return free >= required_bytes
        except Exception:
            return True  # 如果无法检查，假设空间足够
    
    @staticmethod
    def validate_number(value: Any, min_val: Optional[float] = None, max_val: Optional[float] = None, 
                       number_type: type = int) -> bool:
        """验证数字"""
        try:
            if number_type == int:
                num = int(value)
            elif number_type == float:
                num = float(value)
            else:
                raise ValueError("Unsupported number type")
        except (ValueError, TypeError):
            raise ValidationError(f"无效的数字: {value}")
        
        if min_val is not None and num < min_val:
            raise ValidationError(f"数值不能小于 {min_val}")
        
        if max_val is not None and num > max_val:
            raise ValidationError(f"数值不能大于 {max_val}")
        
        return True
    
    @staticmethod
    def validate_string(value: Any, min_length: int = 0, max_length: Optional[int] = None, 
                       pattern: Optional[str] = None, allow_empty: bool = True) -> bool:
        """验证字符串"""
        if not isinstance(value, str):
            raise ValidationError("必须是字符串类型")
        
        if not allow_empty and not value.strip():
            raise ValidationError("字符串不能为空")
        
        if len(value) < min_length:
            raise ValidationError(f"字符串长度不能小于 {min_length}")
        
        if max_length is not None and len(value) > max_length:
            raise ValidationError(f"字符串长度不能大于 {max_length}")
        
        if pattern and not re.match(pattern, value):
            raise ValidationError(f"字符串格式不匹配: {pattern}")
        
        return True
    
    @staticmethod
    def validate_list(value: Any, min_length: int = 0, max_length: Optional[int] = None, 
                     element_validator: Optional[Callable] = None) -> bool:
        """验证列表"""
        if not isinstance(value, list):
            raise ValidationError("必须是列表类型")
        
        if len(value) < min_length:
            raise ValidationError(f"列表长度不能小于 {min_length}")
        
        if max_length is not None and len(value) > max_length:
            raise ValidationError(f"列表长度不能大于 {max_length}")
        
        if element_validator:
            for i, element in enumerate(value):
                try:
                    element_validator(element)
                except ValidationError as e:
                    raise ValidationError(f"列表元素 {i} 验证失败: {e}")
        
        return True
    
    @staticmethod
    def validate_color_palette(palette: List[Tuple[int, int, int, int]], max_colors: int = 16) -> bool:
        """验证颜色调色板"""
        if not isinstance(palette, list):
            raise ValidationError("调色板必须是列表类型")
        
        if len(palette) > max_colors:
            raise ValidationError(f"调色板颜色数量不能超过 {max_colors}")
        
        for i, color in enumerate(palette):
            if not isinstance(color, tuple) or len(color) != 4:
                raise ValidationError(f"调色板颜色 {i} 必须是包含4个值的元组")
            
            for j, value in enumerate(color):
                if not isinstance(value, int) or value < 0 or value > 255:
                    raise ValidationError(f"调色板颜色 {i} 的第 {j} 个值必须是0-255之间的整数")
        
        return True