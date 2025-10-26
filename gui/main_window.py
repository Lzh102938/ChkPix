"""
PNG到CHK转换器 - 主窗口GUI
现代化界面设计，支持实时预览和批量处理
"""

import sys
import os
from pathlib import Path
from typing import Optional
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QPushButton, QLabel, QLineEdit, QFileDialog,
    QProgressBar, QTextEdit, QGroupBox, QCheckBox,
    QSpinBox, QDoubleSpinBox, QSplitter, QMessageBox,
    QMenuBar, QMenu, QStatusBar, QApplication
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QObject, QMimeData
from PyQt6.QtGui import QPixmap, QImage, QDragEnterEvent, QDropEvent, QAction

from core.converter import PNG2CHKConverter
from gui.image_preview import ImagePreviewWidget
from formats.chk_format import CHKFile

class ConversionWorker(QThread):
    """后台转换工作线程"""
    progress_updated = pyqtSignal(int)
    conversion_finished = pyqtSignal(bool, str)
    
    def __init__(self, converter, input_path, output_path, use_clustering):
        super().__init__()
        self.converter = converter
        self.input_path = input_path
        self.output_path = output_path
        self.use_clustering = use_clustering
    
    def run(self):
        """执行转换"""
        try:
            success = self.converter.convert_to_chk(
                self.input_path, self.output_path, self.use_clustering
            )
            self.conversion_finished.emit(success, self.output_path)
        except Exception as e:
            self.conversion_finished.emit(False, str(e))

class MainWindow(QMainWindow):
    """主窗口类"""
    
    def __init__(self):
        super().__init__()
        self.converter = PNG2CHKConverter()
        self.current_image_path = None
        self.current_file_type = None  # 'png' 或 'chk'
        self.is_converting = False
        
        self.init_ui()
        self.setup_menu_bar()
        self.setup_status_bar()
        
    def init_ui(self):
        """初始化用户界面"""
        self.setWindowTitle('PNG到CHK转换器')
        self.setGeometry(100, 100, 960, 618)
        
        # 设置样式
        self.setStyleSheet("""
            QMainWindow {
                background-color: #2b2b2b;
                color: #ffffff;
            }
            QWidget {
                color: #ffffff;
            }
            QLabel {
                color: #ffffff;
                background-color: transparent;
            }
            QGroupBox {
                font-weight: bold;
                border: 2px solid #3a3a3a;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
                color: #ffffff;
                background-color: transparent;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
                color: #ffffff;
            }
            QPushButton {
                background-color: #0078d4;
                color: #ffffff;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
                min-width: 80px;
            }
            QPushButton:hover {
                background-color: #106ebe;
            }
            QPushButton:pressed {
                background-color: #005a9e;
            }
            QPushButton:disabled {
                background-color: #6c6c6c;
                color: #a0a0a0;
            }
            QLineEdit {
                background-color: #1e1e1e;
                color: #ffffff;
                border: 1px solid #3a3a3a;
                padding: 5px;
                border-radius: 3px;
            }
            QTextEdit {
                background-color: #1e1e1e;
                color: #ffffff;
                border: 1px solid #3a3a3a;
                padding: 5px;
                border-radius: 3px;
            }
            QCheckBox {
                color: #ffffff;
                spacing: 5px;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
            }
            QCheckBox::indicator:unchecked {
                border: 2px solid #3a3a3a;
                background-color: #1e1e1e;
                border-radius: 3px;
            }
            QCheckBox::indicator:checked {
                border: 2px solid #0078d4;
                background-color: #0078d4;
                border-radius: 3px;
            }
            QSpinBox {
                background-color: #1e1e1e;
                color: #ffffff;
                border: 1px solid #3a3a3a;
                padding: 3px;
                border-radius: 3px;
            }
            QSpinBox:disabled {
                background-color: #2b2b2b;
                color: #6c6c6c;
            }
            QProgressBar {
                border: 1px solid #3a3a3a;
                border-radius: 3px;
                text-align: center;
                color: #ffffff;
                background-color: #1e1e1e;
            }
            QProgressBar::chunk {
                background-color: #0078d4;
                border-radius: 2px;
            }
            QMenuBar {
                background-color: #2b2b2b;
                color: #ffffff;
                border-bottom: 1px solid #3a3a3a;
            }
            QMenuBar::item {
                background-color: transparent;
                padding: 4px 8px;
            }
            QMenuBar::item:selected {
                background-color: #3a3a3a;
            }
            QMenu {
                background-color: #2b2b2b;
                color: #ffffff;
                border: 1px solid #3a3a3a;
            }
            QMenu::item {
                padding: 5px 20px;
            }
            QMenu::item:selected {
                background-color: #0078d4;
            }
            QStatusBar {
                background-color: #2b2b2b;
                color: #ffffff;
                border-top: 1px solid #3a3a3a;
            }
        """)
        
        # 创建中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        
        # 文件选择区域
        file_group = QGroupBox("文件选择")
        file_layout = QVBoxLayout()
        
        # 输入文件
        input_layout = QHBoxLayout()
        input_layout.addWidget(QLabel("输入文件:"))
        self.input_path_edit = QLineEdit()
        self.input_path_edit.setReadOnly(True)
        input_layout.addWidget(self.input_path_edit)
        self.browse_input_btn = QPushButton("浏览...")
        self.browse_input_btn.clicked.connect(self.browse_input_file)
        input_layout.addWidget(self.browse_input_btn)
        file_layout.addLayout(input_layout)
        
        # 输出文件
        output_layout = QHBoxLayout()
        output_layout.addWidget(QLabel("输出文件:"))
        self.output_path_edit = QLineEdit()
        self.output_path_edit.setReadOnly(True)
        output_layout.addWidget(self.output_path_edit)
        self.browse_output_btn = QPushButton("浏览...")
        self.browse_output_btn.clicked.connect(self.browse_output_file)
        output_layout.addWidget(self.browse_output_btn)
        file_layout.addLayout(output_layout)
        
        file_group.setLayout(file_layout)
        main_layout.addWidget(file_group)
        
        # 参数设置区域
        settings_group = QGroupBox("参数设置")
        settings_layout = QHBoxLayout()
        
        # 聚类设置
        clustering_layout = QHBoxLayout()
        self.clustering_check = QCheckBox("启用颜色聚类")
        self.clustering_check.stateChanged.connect(self.on_clustering_changed)
        clustering_layout.addWidget(self.clustering_check)
        
        clustering_layout.addWidget(QLabel("聚类数量:"))
        self.cluster_count_spinbox = QSpinBox()
        self.cluster_count_spinbox.setRange(2, 16)
        self.cluster_count_spinbox.setValue(16)
        self.cluster_count_spinbox.setEnabled(False)
        clustering_layout.addWidget(self.cluster_count_spinbox)
        
        settings_layout.addLayout(clustering_layout)
        settings_layout.addStretch()
        
        settings_group.setLayout(settings_layout)
        main_layout.addWidget(settings_group)
        
        # 图像预览区域
        preview_group = QGroupBox("图像预览")
        preview_layout = QVBoxLayout()
        self.image_preview = ImagePreviewWidget()
        preview_layout.addWidget(self.image_preview)
        preview_group.setLayout(preview_layout)
        main_layout.addWidget(preview_group)
        
        # 操作按钮区域
        button_layout = QHBoxLayout()
        
        self.preview_btn = QPushButton("预览转换")
        self.preview_btn.clicked.connect(self.preview_conversion)
        self.preview_btn.setEnabled(False)
        button_layout.addWidget(self.preview_btn)
        
        self.convert_btn = QPushButton("开始转换")
        self.convert_btn.clicked.connect(self.start_conversion)
        self.convert_btn.setEnabled(False)
        button_layout.addWidget(self.convert_btn)
        
        main_layout.addLayout(button_layout)
        
        # 信息显示区域
        info_group = QGroupBox("信息")
        info_layout = QVBoxLayout()
        self.info_text = QTextEdit()
        self.info_text.setReadOnly(True)
        self.info_text.setMaximumHeight(80)
        info_layout.addWidget(self.info_text)
        info_group.setLayout(info_layout)
        main_layout.addWidget(info_group)
        
        # 启用拖拽
        self.setAcceptDrops(True)
    
    def setup_menu_bar(self):
        """设置菜单栏"""
        menubar: Optional[QMenuBar] = self.menuBar()
        if menubar is None:
            return
        
        # 文件菜单
        file_menu: Optional[QMenu] = menubar.addMenu('文件')
        if file_menu is not None:
            open_action = QAction('打开...', self)
            open_action.setShortcut('Ctrl+O')
            open_action.triggered.connect(self.browse_input_file)
            file_menu.addAction(open_action)
            
            save_action = QAction('另存为...', self)
            save_action.setShortcut('Ctrl+S')
            save_action.triggered.connect(self.browse_output_file)
            file_menu.addAction(save_action)
            
            file_menu.addSeparator()
            
            exit_action = QAction('退出', self)
            exit_action.setShortcut('Ctrl+Q')
            exit_action.triggered.connect(self.close)
            file_menu.addAction(exit_action)
        
        # 编辑菜单
        edit_menu: Optional[QMenu] = menubar.addMenu('编辑')
        if edit_menu is not None:
            preview_action = QAction('预览转换', self)
            preview_action.setShortcut('Ctrl+P')
            preview_action.triggered.connect(self.preview_conversion)
            edit_menu.addAction(preview_action)
            
            convert_action = QAction('开始转换', self)
            convert_action.setShortcut('Ctrl+R')
            convert_action.triggered.connect(self.start_conversion)
            edit_menu.addAction(convert_action)
        
        # 帮助菜单
        help_menu: Optional[QMenu] = menubar.addMenu('帮助')
        if help_menu is not None:
            about_action = QAction('关于', self)
            about_action.triggered.connect(self.show_about)
            help_menu.addAction(about_action)
    
    def setup_status_bar(self):
        """设置状态栏"""
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("就绪")
    
    def browse_input_file(self):
        """浏览输入文件"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择文件", "", "支持的文件 (*.png *.chk)"
        )
        
        if file_path:
            self.load_file(file_path)
    
    def browse_output_file(self):
        """浏览输出文件"""
        if self.current_file_type == 'png':
            # PNG转CHK
            file_path, _ = QFileDialog.getSaveFileName(
                self, "保存CHK文件", "", "CHK文件 (*.chk)"
            )
        elif self.current_file_type == 'chk':
            # CHK转PNG
            file_path, _ = QFileDialog.getSaveFileName(
                self, "保存PNG文件", "", "PNG文件 (*.png)"
            )
        else:
            file_path = ""
        
        if file_path:
            self.output_path_edit.setText(file_path)
    
    def load_file(self, file_path: str):
        """加载文件（PNG或CHK）"""
        if file_path.lower().endswith('.png'):
            self.current_file_type = 'png'
            self.current_image_path = file_path
            self.input_path_edit.setText(file_path)
            
            # 自动生成输出文件名
            output_path = os.path.splitext(file_path)[0] + '.chk'
            self.output_path_edit.setText(output_path)
            
            # 加载并显示图像
            self.load_and_display_image(file_path)
            
        elif file_path.lower().endswith('.chk'):
            self.current_file_type = 'chk'
            self.current_image_path = file_path
            self.input_path_edit.setText(file_path)
            
            # 自动生成输出文件名
            output_path = os.path.splitext(file_path)[0] + '.png'
            self.output_path_edit.setText(output_path)
            
            # 加载并显示CHK文件
            self.load_and_display_chk(file_path)
            
        # 启用按钮
        self.preview_btn.setEnabled(True)
        self.convert_btn.setEnabled(True)
    
    def on_clustering_changed(self, state):
        """聚类选项改变"""
        self.cluster_count_spinbox.setEnabled(state == Qt.CheckState.Checked.value)
    
    def load_and_display_image(self, image_path: str):
        """加载并显示PNG图像"""
        if not image_path:
            raise ValueError("图像路径不能为空")
            
        try:
            self.image_preview.load_original_image(image_path)
            self.status_bar.showMessage(f"已加载PNG图像: {os.path.basename(image_path)}")
        except Exception as e:
            msg = QMessageBox(self)
            msg.setIcon(QMessageBox.Icon.Critical)
            msg.setWindowTitle("错误")
            msg.setText(f"加载图像失败: {e}")
            msg.setStyleSheet("QMessageBox { background-color: #000000; color: #ffffff; }")
            msg.exec()
            self.status_bar.showMessage("图像加载失败")
    
    def load_and_display_chk(self, chk_path: str):
        """加载并显示CHK文件"""
        if not chk_path:
            raise ValueError("CHK文件路径不能为空")
            
        try:
            # 加载CHK文件
            chk_file = CHKFile.from_file(chk_path)
            
            # 转换为图像数组
            image_array = chk_file.to_image_array()
            
            # 显示图像
            self.image_preview.display_images(image_array, image_array)
            
            self.status_bar.showMessage(f"已加载CHK文件: {os.path.basename(chk_path)}")
        except Exception as e:
            msg = QMessageBox(self)
            msg.setIcon(QMessageBox.Icon.Critical)
            msg.setWindowTitle("错误")
            msg.setText(f"加载CHK文件失败: {e}")
            msg.setStyleSheet("QMessageBox { background-color: #000000; color: #ffffff; }")
            msg.exec()
            self.status_bar.showMessage("CHK文件加载失败")
    
    def preview_conversion(self):
        """预览转换"""
        if not self.current_image_path or not self.current_file_type:
            return
        
        try:
            if self.current_file_type == 'png':
                self.preview_png_to_chk()
            elif self.current_file_type == 'chk':
                self.preview_chk_to_png()
        except Exception as e:
            msg = QMessageBox(self)
            msg.setIcon(QMessageBox.Icon.Critical)
            msg.setWindowTitle("错误")
            msg.setText(f"预览生成失败: {e}")
            msg.setStyleSheet("QMessageBox { background-color: #000000; color: #ffffff; }")
            msg.exec()
            self.status_bar.showMessage("预览生成失败")
    
    def preview_png_to_chk(self):
        """预览PNG到CHK转换"""
        if not self.current_image_path:
            raise Exception("未选择输入文件")
            
        # 加载图像
        from PIL import Image
        import numpy as np
        
        image = Image.open(self.current_image_path)
        if image.mode != 'RGBA':
            image = image.convert('RGBA')
        
        image_data = np.array(image)
        width, height = image.size
        
        # 处理图像
        processed_data = self.converter.process_image_data(image_data)
        
        # 生成预览
        preview_data = self.converter.generate_preview(image_data, processed_data)
        
        # 显示预览
        self.image_preview.display_images(image_data, preview_data)
        
        # 更新信息
        self.info_text.append(f"PNG到CHK预览生成完成:")
        self.info_text.append(f"- 图像尺寸: {width} x {height}")
        self.info_text.append(f"- 颜色聚类: {'启用' if self.clustering_check.isChecked() else '禁用'}")
        
        self.status_bar.showMessage("PNG到CHK预览生成完成")
    
    def preview_chk_to_png(self):
        """预览CHK到PNG转换（实际上是显示CHK文件）"""
        if not self.current_image_path:
            raise Exception("未选择输入文件")
            
        try:
            # 加载CHK文件
            chk_file = CHKFile.from_file(self.current_image_path)
            
            # 转换为图像数组
            image_array = chk_file.to_image_array()
            
            # 显示图像（原始和预览都是同一个）
            self.image_preview.display_images(image_array, image_array)
            
            # 更新信息
            self.info_text.append(f"CHK到PNG预览生成完成:")
            self.info_text.append(f"- 图像尺寸: {image_array.shape[1]} x {image_array.shape[0]}")
            
            self.status_bar.showMessage("CHK到PNG预览生成完成")
        except Exception as e:
            raise Exception(f"CHK到PNG预览失败: {e}")
    
    def start_conversion(self):
        """开始转换"""
        input_path = self.current_image_path
        output_path = self.output_path_edit.text()
        
        if not input_path or not output_path:
            msg = QMessageBox(self)
            msg.setIcon(QMessageBox.Icon.Warning)
            msg.setWindowTitle("警告")
            msg.setText("请选择输入和输出文件")
            msg.setStyleSheet("QMessageBox { background-color: #000000; color: #ffffff; }")
            msg.exec()
            return
        
        if self.is_converting:
            return
        
        self.is_converting = True
        
        # 禁用相关控件
        self.preview_btn.setEnabled(False)
        self.convert_btn.setEnabled(False)
        self.browse_input_btn.setEnabled(False)
        self.browse_output_btn.setEnabled(False)
        
        if self.current_file_type == 'png':
            # 启动PNG到CHK转换工作线程
            self.worker = ConversionWorker(
                self.converter,
                input_path,
                output_path,
                self.clustering_check.isChecked()
            )
            self.worker.progress_updated.connect(self.update_progress)
            self.worker.conversion_finished.connect(self.on_conversion_finished)
            self.worker.start()
        elif self.current_file_type == 'chk':
            # 直接进行CHK到PNG转换
            try:
                chk_file = CHKFile.from_file(input_path)
                chk_file.save_as_png(output_path)
                self.on_conversion_finished(True, output_path)
            except Exception as e:
                self.on_conversion_finished(False, str(e))
    
    def update_progress(self, value: int):
        """更新进度"""
        # 进度更新逻辑
        pass
    
    def on_conversion_finished(self, success: bool, message: str):
        """转换完成"""
        self.is_converting = False
        
        # 恢复控件状态
        self.preview_btn.setEnabled(True)
        self.convert_btn.setEnabled(True)
        self.browse_input_btn.setEnabled(True)
        self.browse_output_btn.setEnabled(True)
        
        if success:
            msg = QMessageBox(self)
            msg.setIcon(QMessageBox.Icon.Information)
            msg.setWindowTitle("成功")
            msg.setText(f"转换完成: {message}")
            msg.setStyleSheet("QMessageBox { background-color: #000000; color: #ffffff; }")
            msg.exec()
            self.status_bar.showMessage("转换完成")
        else:
            msg = QMessageBox(self)
            msg.setIcon(QMessageBox.Icon.Critical)
            msg.setWindowTitle("错误")
            msg.setText(f"转换失败: {message}")
            msg.setStyleSheet("QMessageBox { background-color: #000000; color: #ffffff; }")
            msg.exec()
            self.status_bar.showMessage("转换失败")
    
    def show_about(self):
        """显示关于对话框"""
        msg = QMessageBox(self)
        msg.setIcon(QMessageBox.Icon.Information)
        msg.setWindowTitle("关于")
        msg.setText("PNG到CHK转换器 v1.0")
        msg.setStyleSheet("QMessageBox { background-color: #000000; color: #ffffff; }")
        msg.exec()
        # QMessageBox.about(
        #     self,
        #     "关于PNG到CHK转换器",
        #     "PNG到CHK转换器 v1.0.0\n\n"
        #     "这是一个现代化的图像转换工具，可以将PNG图像转换为CHK格式，\n"
        #     "也可以将CHK文件转换为PNG图像。\n"
        #     "支持实时预览、颜色聚类等功能。"
        # )
    
    def dragEnterEvent(self, event: QDragEnterEvent):
        """拖拽进入事件"""
        mime_data: Optional[QMimeData] = event.mimeData()
        if mime_data is not None and mime_data.hasUrls():
            urls = mime_data.urls()
            if urls:
                file_path = urls[0].toLocalFile().lower()
                if file_path.endswith('.png') or file_path.endswith('.chk'):
                    event.acceptProposedAction()
    
    def dropEvent(self, event: QDropEvent):
        """拖拽放下事件"""
        mime_data: Optional[QMimeData] = event.mimeData()
        if mime_data is not None:
            urls = mime_data.urls()
            if urls:
                file_path = urls[0].toLocalFile()
                if file_path.lower().endswith('.png') or file_path.lower().endswith('.chk'):
                    self.load_file(file_path)
                    event.acceptProposedAction()