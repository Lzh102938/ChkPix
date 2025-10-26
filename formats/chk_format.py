"""
CHK文件格式处理模块
定义CHK文件的结构和读写操作
"""

import struct
import numpy as np
from typing import List, Tuple, Optional, Dict
from dataclasses import dataclass
import logging
from PIL import Image

logger = logging.getLogger(__name__)

@dataclass
class CHKHeader:
    """CHK文件头结构"""
    
    # 文件头数据 (160字节)
    header_data: bytes = (
        b'\x78\x65\x74\x00\x00\x00\x00\x00\xfc\x00\x04\x00\xe0\x00\x04\x00'
        b'\xe0\x00\x04\x00\x07\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
        b'\x06\x00\x00\x00\x00\x00\x00\x00\x50\x00\x00\x00\x50\x00\x00\x00'
        b'\xa0\x33\xae\x0a\x8c\xf2\xbe\x08\x00\x00\x00\x00\xa0\x00\x00\x00'
        b'\x00\x01\x09\x0a\x04\x01\x04\x45\x38\x00\x00\x00\x20\x00\x00\x00'
        b'\x28\x00\x00\x00\x28\x00\x00\x00\x66\x6f\x6e\x74\x6a\x70\x00\x00'
        b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
        b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
        b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
        b'\x00\x00\x00\x00\x00\x00\x00\x00\x01\x00\x00\x00\x00\x00\x00\x00'
    )
    
    def to_bytes(self) -> bytes:
        """转换为字节流"""
        return self.header_data
    
    @classmethod
    def from_bytes(cls, data: bytes) -> 'CHKHeader':
        """从字节流解析"""
        if len(data) < 160:
            raise ValueError("Invalid CHK header length")
        return cls(header_data=data[:160])

@dataclass
class CHKTail:
    """CHK文件尾结构"""
    
    # 文件尾数据 (28字节)
    tail_data: bytes = (
        b'\x28\x00\x00\x00\x2c\x00\x00\x00\x3c\x00\x00\x00\x48\x00\x00\x00'
        b'\x4c\x00\x00\x00\x50\x00\x00\x00\x54\x00\x00\x00'
    )
    
    def to_bytes(self) -> bytes:
        """转换为字节流"""
        return self.tail_data
    
    @classmethod
    def from_bytes(cls, data: bytes) -> 'CHKTail':
        """从字节流解析"""
        if len(data) < 28:
            raise ValueError("Invalid CHK tail length")
        return cls(tail_data=data[:28])

@dataclass
class CHKPalette:
    """CHK调色板结构"""
    
    colors: List[Tuple[int, int, int, int]]  # RGBA颜色列表
    
    def __post_init__(self):
        """初始化后处理"""
        if len(self.colors) != 16:
            raise ValueError("CHK palette must have exactly 16 colors")
    
    def to_bytes(self) -> bytes:
        """转换为字节流"""
        # 使用numpy优化字节转换
        color_array = np.array(self.colors, dtype=np.uint8)
        return color_array.tobytes()
    
    @classmethod
    def from_bytes(cls, data: bytes) -> 'CHKPalette':
        """从字节流解析"""
        if len(data) < 64:  # 16 colors * 4 bytes
            raise ValueError("Invalid CHK palette length")
        
        # 使用numpy优化解析
        color_array = np.frombuffer(data[:64], dtype=np.uint8).reshape(16, 4)
        colors = [tuple(row) for row in color_array]
        
        return cls(colors=colors)
    
    @classmethod
    def create_original_palette(cls) -> 'CHKPalette':
        """创建原始调色板"""
        # 复刻C++版本的原始调色板
        rgb_a_values = [
            (0xFD, 0xF5), (0xFF, 0x67), (0x00, 0x00), (0xFF, 0xBC),
            (0x6D, 0xF9), (0xFF, 0x00), (0xFF, 0x8B), (0xFF, 0xE9),
            (0x0A, 0xFE), (0xFF, 0xA9), (0xFF, 0xD1), (0xFD, 0xFF),
            (0x0B, 0x80), (0xFF, 0x7A), (0xB3, 0xFE), (0xFF, 0xDF)
        ]
        
        colors = []
        for rgb_val, alpha_val in rgb_a_values:
            colors.append((rgb_val, rgb_val, rgb_val, alpha_val))
        
        return cls(colors=colors)

class CHKImageData:
    """CHK图像数据结构"""
    
    def __init__(self, width: int, height: int):
        self.width = width
        self.height = height
        self.pixel_indices = np.zeros((height, width), dtype=np.uint8)
    
    def set_pixel(self, x: int, y: int, color_index: int):
        """设置像素颜色索引"""
        if 0 <= x < self.width and 0 <= y < self.height:
            self.pixel_indices[y, x] = color_index
    
    def get_pixel(self, x: int, y: int) -> int:
        """获取像素颜色索引"""
        if 0 <= x < self.width and 0 <= y < self.height:
            return self.pixel_indices[y, x]
        return 0
    
    def to_bytes(self) -> bytes:
        """转换为CHK格式的字节流 - 优化版本"""
        # 预分配输出缓冲区
        height, width = self.pixel_indices.shape
        rows_blocks = (height + 7) // 8
        cols_blocks = (width + 31) // 32
        
        # 计算预期输出大小
        expected_size = rows_blocks * cols_blocks * 8 * 16  # 每块16字节
        output_buffer = bytearray(expected_size)
        buffer_index = 0
        
        for i in range(rows_blocks):
            for j in range(cols_blocks):
                # 提取当前块的数据
                y_start = 8 * i
                y_end = min(8 * (i + 1), height)
                x_start = 32 * j
                x_end = min(32 * (j + 1), width)
                
                block_data = self.pixel_indices[y_start:y_end, x_start:x_end]
                
                # 处理块中的每一行
                for row_idx in range(8):
                    if row_idx < len(block_data):
                        row = block_data[row_idx]
                        # 处理行中的每两个像素
                        for k in range(0, 32, 2):
                            if k < len(row) - 1:
                                pixel1 = row[k] & 0x0F
                                pixel2 = (row[k + 1] & 0x0F) << 4
                                output_buffer[buffer_index] = pixel1 | pixel2
                                buffer_index += 1
                            elif k < len(row):
                                # 处理奇数个像素的情况
                                pixel1 = row[k] & 0x0F
                                output_buffer[buffer_index] = pixel1
                                buffer_index += 1
                            else:
                                # 填充空白像素
                                output_buffer[buffer_index] = 0
                                buffer_index += 1
                    else:
                        # 填充空行
                        for _ in range(16):
                            output_buffer[buffer_index] = 0
                            buffer_index += 1
        
        return bytes(output_buffer[:buffer_index])
    
    @classmethod
    def from_bytes(cls, data: bytes, width: int, height: int) -> 'CHKImageData':
        """从CHK格式的字节流解析"""
        image_data = cls(width, height)
        
        data_index = 0
        rows_blocks = (height + 7) // 8
        cols_blocks = (width + 31) // 32
        
        for i in range(rows_blocks):
            for j in range(cols_blocks):
                for k in range(8):
                    for a in range(0, 32, 2):  # 每次处理两个像素
                        y = 8 * i + k
                        x1 = 32 * j + a
                        x2 = x1 + 1
                        
                        if y < height and x1 < width and data_index < len(data):
                            byte_value = data[data_index]
                            
                            # 提取两个像素的颜色索引
                            color_index1 = byte_value & 0x0F
                            color_index2 = (byte_value >> 4) & 0x0F
                            
                            image_data.set_pixel(x1, y, color_index1)
                            if x2 < width:
                                image_data.set_pixel(x2, y, color_index2)
                            
                            data_index += 1
        
        return image_data

class CHKFile:
    """CHK文件类"""
    
    def __init__(self):
        self.header = CHKHeader()
        self.tail = CHKTail()
        self.palette = CHKPalette.create_original_palette()
        self.image_data = None
        self.use_clustering = False
    
    def set_image_data(self, image_data: np.ndarray):
        """设置图像数据"""
        height, width, channels = image_data.shape
        self.image_data = CHKImageData(width, height)
        
        # 如果需要颜色匹配，在这里进行
        # 目前我们假设输入已经是颜色索引
        
        # 向量化复制图像数据
        self.image_data.pixel_indices = image_data[:, :, 0].astype(np.uint8)
    
    def to_bytes(self) -> bytes:
        """转换为CHK文件字节流"""
        if not self.image_data:
            raise ValueError("Image data not set")
        
        # 使用bytearray优化连接操作
        result = bytearray()
        result.extend(self.header.to_bytes())
        result.extend(self.image_data.to_bytes())
        result.extend(self.palette.to_bytes())
        result.extend(self.tail.to_bytes())
        
        return bytes(result)
    
    @classmethod
    def from_file(cls, file_path: str) -> 'CHKFile':
        """从文件路径加载CHK文件"""
        if not file_path:
            raise ValueError("File path cannot be empty")
            
        with open(file_path, 'rb') as f:
            data = f.read()
        return cls.from_bytes(data)
    
    @classmethod
    def from_bytes(cls, data: bytes) -> 'CHKFile':
        """从字节流解析CHK文件"""
        if len(data) < 160 + 28:  # 最小CHK文件大小
            raise ValueError("Invalid CHK file length")
        
        file = cls()
        
        # 解析头部 (160字节)
        file.header = CHKHeader.from_bytes(data[:160])
        
        # 计算图像数据和调色板的位置
        # 头部(160) + 图像数据 + 调色板(64) + 尾部(28)
        # 图像数据大小需要计算
        image_data_start = 160
        palette_start = len(data) - 28 - 64  # 调色板在尾部前
        tail_start = len(data) - 28
        
        # 解析调色板
        file.palette = CHKPalette.from_bytes(data[palette_start:palette_start+64])
        
        # 解析尾部
        file.tail = CHKTail.from_bytes(data[tail_start:])
        
        # 从文件大小推断图像尺寸
        # 图像数据大小 = 总大小 - 头部 - 调色板 - 尾部
        image_data_size = palette_start - image_data_start
        
        # 根据CHK格式反推图像尺寸
        # 每个块是 8行 x 32列，每行16字节，每块128字节
        # 通过数据大小推断图像尺寸
        # 先尝试默认尺寸 512x1024
        width, height = 512, 1024
        expected_size_512_1024 = ((512 + 31) // 32) * ((1024 + 7) // 8) * 128
        
        # 如果不匹配，尝试 2048x4096
        if image_data_size != expected_size_512_1024:
            expected_size_2048_4096 = ((2048 + 31) // 32) * ((4096 + 7) // 8) * 128
            if image_data_size == expected_size_2048_4096:
                width, height = 2048, 4096
        
        # 解析图像数据
        image_data_bytes = data[image_data_start:palette_start]
        file.image_data = CHKImageData.from_bytes(
            image_data_bytes, 
            width, 
            height
        )
        
        return file
    
    def to_image_array(self) -> np.ndarray:
        """将CHK文件转换为图像数组"""
        if not self.image_data or not self.palette:
            raise ValueError("CHK file data incomplete")
        
        # 创建RGBA图像数组
        height, width = self.image_data.pixel_indices.shape
        image_array = np.zeros((height, width, 4), dtype=np.uint8)
        
        # 使用调色板将索引转换为颜色
        for y in range(height):
            for x in range(width):
                color_index = self.image_data.get_pixel(x, y)
                if color_index < len(self.palette.colors):
                    image_array[y, x] = self.palette.colors[color_index]
        
        return image_array
    
    def save_as_png(self, output_path: str):
        """保存为PNG文件"""
        image_array = self.to_image_array()
        image = Image.fromarray(image_array, 'RGBA')
        image.save(output_path)