"""
图像预览组件
支持原始图像和转换后预览的双视图显示
"""

import numpy as np
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QScrollArea, QGroupBox, QSplitter
)
from PyQt6.QtCore import Qt, QPoint, pyqtSignal
from PyQt6.QtGui import QPixmap, QImage, QPainter, QPen, QColor, QWheelEvent
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from gui.main_window import MainWindow

class ImageViewer(QLabel):
    """图像查看器组件"""
    
    def __init__(self):
        super().__init__()
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet("background-color: #1e1e1e; border: 1px solid #3a3a3a; color: #ffffff;")
        self.setMinimumSize(180, 180)
        
        self.original_pixmap = None
        self.scale_factor = 1.0
        self.pan_point = QPoint(0, 0)
        self.is_panning = False
        self.last_pan_point = QPoint(0, 0)
        
        self.setMouseTracking(True)
        
    def set_pixmap(self, pixmap: QPixmap):
        """设置图像"""
        self.original_pixmap = pixmap
        self.update_display()
    
    def update_display(self):
        """更新显示"""
        if self.original_pixmap:
            scaled_pixmap = self.original_pixmap.scaled(
                self.original_pixmap.size() * self.scale_factor,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            self.setPixmap(scaled_pixmap)
    
    def wheelEvent(self, event: QWheelEvent):
        """鼠标滚轮事件 - 缩放"""
        if self.original_pixmap:
            # 计算缩放因子
            angle_delta = event.angleDelta().y()
            zoom_factor = 1.1 if angle_delta > 0 else 0.9
            
            # 限制缩放范围
            new_scale = self.scale_factor * zoom_factor
            if 0.1 <= new_scale <= 10.0:
                self.scale_factor = new_scale
                self.update_display()
    
    def mousePressEvent(self, event):
        """鼠标按下事件 - 开始平移"""
        if event.button() == Qt.MouseButton.MiddleButton and self.original_pixmap:
            self.is_panning = True
            self.last_pan_point = event.pos()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
    
    def mouseMoveEvent(self, event):
        """鼠标移动事件"""
        if self.is_panning:
            # 计算平移偏移
            delta = event.pos() - self.last_pan_point
            self.pan_point += delta
            self.last_pan_point = event.pos()
            
            # 更新显示位置
            if self.pixmap():
                self.move(self.pan_point)
        else:
            # 显示鼠标位置信息
            if self.original_pixmap and self.pixmap():
                # 计算原始图像坐标
                label_pos = event.pos()
                pixmap_pos = label_pos - QPoint(
                    (self.width() - self.pixmap().width()) // 2,
                    (self.height() - self.pixmap().height()) // 2
                )
                
                if 0 <= pixmap_pos.x() < self.pixmap().width() and \
                   0 <= pixmap_pos.y() < self.pixmap().height():
                    # 转换为原始图像坐标
                    orig_x = int(pixmap_pos.x() / self.scale_factor)
                    orig_y = int(pixmap_pos.y() / self.scale_factor)
                    
                    if 0 <= orig_x < self.original_pixmap.width() and \
                       0 <= orig_y < self.original_pixmap.height():
                        # 向上查找包含 update_pixel_info 方法的父组件
                        parent = self.parent()
                        while parent:
                            # 使用hasattr和callable检查方法是否存在且可调用
                            update_method = getattr(parent, 'update_pixel_info', None)
                            if update_method is not None and callable(update_method):
                                update_method(orig_x, orig_y)
                                break
                            parent = parent.parent() if parent.parent() else None
    
    def mouseReleaseEvent(self, event):
        """鼠标释放事件 - 结束平移"""
        if event.button() == Qt.MouseButton.MiddleButton:
            self.is_panning = False
            self.setCursor(Qt.CursorShape.ArrowCursor)

class ImagePreviewWidget(QWidget):
    """图像预览组件"""
    
    def __init__(self):
        super().__init__()
        self.init_ui()
        
    def init_ui(self):
        """初始化界面"""
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        
        # 创建分割器
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # 创建原始图像查看器
        self.original_viewer = ImageViewer()
        original_group = QGroupBox("原始图像")
        original_group.setStyleSheet("""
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
        """)
        original_layout = QVBoxLayout()
        original_layout.addWidget(self.original_viewer)
        original_group.setLayout(original_layout)
        
        # 创建预览图像查看器
        self.preview_viewer = ImageViewer()
        preview_group = QGroupBox("转换预览")
        preview_group.setStyleSheet("""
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
        """)
        preview_layout = QVBoxLayout()
        preview_layout.addWidget(self.preview_viewer)
        preview_group.setLayout(preview_layout)
        
        # 添加到分割器
        splitter.addWidget(original_group)
        splitter.addWidget(preview_group)
        splitter.setSizes([350, 350])
        
        layout.addWidget(splitter)
        self.setLayout(layout)
        
        # 像素信息标签
        self.pixel_info_label = QLabel("鼠标悬停以查看像素信息")
        self.pixel_info_label.setStyleSheet("background-color: #1e1e1e; color: #ffffff; padding: 5px; font-family: Consolas; border: 1px solid #3a3a3a; border-radius: 3px;")
        layout.addWidget(self.pixel_info_label)
    
    def update_pixel_info(self, x: int, y: int):
        """更新像素信息显示"""
        self.pixel_info_label.setText(f"坐标: ({x}, {y})")
    
    def display_images(self, original_image: np.ndarray, preview_image: np.ndarray):
        """显示原始图像和预览图像"""
        # 转换numpy数组为QImage
        original_qimage = self.numpy_to_qimage(original_image)
        preview_qimage = self.numpy_to_qimage(preview_image)
        
        # 转换为QPixmap并设置
        original_pixmap = QPixmap.fromImage(original_qimage)
        preview_pixmap = QPixmap.fromImage(preview_qimage)
        
        self.original_viewer.set_pixmap(original_pixmap)
        self.preview_viewer.set_pixmap(preview_pixmap)
    
    def numpy_to_qimage(self, numpy_array: np.ndarray) -> QImage:
        """将numpy数组转换为QImage"""
        if len(numpy_array.shape) != 3:
            raise ValueError("数组必须是3维的 (height, width, channels)")
        
        height, width, channels = numpy_array.shape
        
        # 根据通道数选择合适的格式
        if channels == 4:
            # RGBA格式
            bytes_per_line = 4 * width
            qimage = QImage(
                numpy_array.data, width, height, 
                bytes_per_line, QImage.Format.Format_RGBA8888
            )
        elif channels == 3:
            # RGB格式
            bytes_per_line = 3 * width
            qimage = QImage(
                numpy_array.data, width, height, 
                bytes_per_line, QImage.Format.Format_RGB888
            )
        else:
            # 灰度图像 (假设为单通道)
            if channels != 1:
                raise ValueError(f"不支持的通道数: {channels}")
            qimage = QImage(
                numpy_array.data, width, height, 
                width, QImage.Format.Format_Grayscale8
            )
        
        # 返回副本以避免内存问题
        return qimage.copy()
    
    def load_original_image(self, image_path: str):
        """加载原始图像"""
        try:
            # 加载图像
            image = QImage(image_path)
            if image.isNull():
                raise ValueError("无法加载图像")
            
            # 转换为numpy数组进行处理
            from PIL import Image
            pil_image = Image.open(image_path).convert('RGBA')
            self.original_image_data = np.array(pil_image)
            
            # 显示图像
            pixmap = QPixmap.fromImage(image)
            self.original_viewer.set_pixmap(pixmap)
            
        except Exception as e:
            raise ValueError(f"加载图像失败: {e}")