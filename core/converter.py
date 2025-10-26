"""
PNG到CHK转换器核心模块
完全复刻C++版本的图像处理逻辑
"""

import numpy as np
from PIL import Image
from typing import Tuple, List, Optional, Dict
import struct
from sklearn.cluster import MiniBatchKMeans
from skimage.color import rgb2lab, lab2rgb
import logging

logger = logging.getLogger(__name__)

class ColorMatcher:
    """颜色匹配器 - 基于RGB和Alpha值的最近邻匹配"""
    
    # 原始透明度调色板 (复刻C++版本)
    RGB_A = np.array([
        [0xFD, 0xF5], [0xFF, 0x67], [0x00, 0x00], [0xFF, 0xBC],
        [0x6D, 0xF9], [0xFF, 0x00], [0xFF, 0x8B], [0xFF, 0xE9],
        [0x0A, 0xFE], [0xFF, 0xA9], [0xFF, 0xD1], [0xFD, 0xFF],
        [0x0B, 0x80], [0xFF, 0x7A], [0xB3, 0xFE], [0xFF, 0xDF]
    ], dtype=np.uint8)
    
    # 预计算调色板距离矩阵以提高性能
    PALETTE_RGB = RGB_A[:, 0]
    PALETTE_ALPHA = RGB_A[:, 1]
    
    @staticmethod
    def calculate_distance_2d(x1: int, x2: int, y1: int, y2: int) -> float:
        """计算二维欧氏距离 (复刻C++版本)"""
        # 转换为 float64 避免溢出
        dx = np.float64(x1) - np.float64(x2)
        dy = np.float64(y1) - np.float64(y2)
        return np.sqrt(dx * dx + dy * dy)
    
    @classmethod
    def match_color(cls, rgb: int, alpha: int) -> int:
        """匹配最接近的颜色索引 - 优化后的向量化版本"""
        # 向量化计算所有颜色与调色板的距离
        distances = np.sqrt(
            (cls.PALETTE_RGB.astype(np.float64) - np.float64(rgb)) ** 2 +
            (cls.PALETTE_ALPHA.astype(np.float64) - np.float64(alpha)) ** 2
        )
        
        # 返回最小距离的索引（确保返回int类型）
        return int(np.argmin(distances))
    
    @classmethod
    def match_colors_vectorized(cls, rgb_array: np.ndarray, alpha_array: np.ndarray) -> np.ndarray:
        """向量化匹配多个颜色 - 极大提升性能"""
        # 将输入数组转换为合适的数据类型
        rgb_array = rgb_array.astype(np.float64)
        alpha_array = alpha_array.astype(np.float64)
        
        # 计算所有像素与所有调色板颜色的距离
        # 结果形状: (height*width, 16)
        rgb_diff = rgb_array[:, np.newaxis] - cls.PALETTE_RGB.astype(np.float64)
        alpha_diff = alpha_array[:, np.newaxis] - cls.PALETTE_ALPHA.astype(np.float64)
        
        distances = np.sqrt(rgb_diff**2 + alpha_diff**2)
        
        # 返回每个像素最匹配的颜色索引
        return np.argmin(distances, axis=1)

class CHKHeader:
    """CHK文件头结构 (复刻C++版本)"""
    
    HEADER_DATA = np.array([
        0x78, 0x65, 0x74, 0x00, 0x00, 0x00, 0x00, 0x00, 0xfc, 0x00, 0x04, 0x00, 0xe0, 0x00, 0x04, 0x00,
        0xe0, 0x00, 0x04, 0x00, 0x07, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
        0x06, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x50, 0x00, 0x00, 0x00, 0x50, 0x00, 0x00, 0x00,
        0xa0, 0x33, 0xae, 0x0a, 0x8c, 0xf2, 0xbe, 0x08, 0x00, 0x00, 0x00, 0x00, 0xa0, 0x00, 0x00, 0x00,
        0x00, 0x01, 0x09, 0x0a, 0x04, 0x01, 0x04, 0x45, 0x38, 0x00, 0x00, 0x00, 0x20, 0x00, 0x00, 0x00,
        0x28, 0x00, 0x00, 0x00, 0x28, 0x00, 0x00, 0x00, 0x66, 0x6f, 0x6e, 0x74, 0x6a, 0x70, 0x00, 0x00,
        0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
        0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
        0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
        0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00
    ], dtype=np.uint8)
    
    @classmethod
    def get_header(cls) -> bytes:
        """获取文件头数据"""
        return cls.HEADER_DATA.tobytes()

class CHKTail:
    """CHK文件尾结构 (复刻C++版本)"""
    
    TAIL_DATA = np.array([
        0x28, 0x00, 0x00, 0x00, 0x2c, 0x00, 0x00, 0x00, 0x3c, 0x00, 0x00, 0x00, 0x48, 0x00, 0x00, 0x00,
        0x4c, 0x00, 0x00, 0x00, 0x50, 0x00, 0x00, 0x00, 0x54, 0x00, 0x00, 0x00
    ], dtype=np.uint8)
    
    @classmethod
    def get_tail(cls) -> bytes:
        """获取文件尾数据"""
        return cls.TAIL_DATA.tobytes()

class PaletteManager:
    """调色板管理器"""
    
    @staticmethod
    def create_original_palette() -> List[Tuple[int, int, int, int]]:
        """创建原始调色板 (复刻C++版本)"""
        palette = []
        for i in range(16):
            rgb_val = ColorMatcher.RGB_A[i][0]
            alpha_val = ColorMatcher.RGB_A[i][1]
            # 创建RGB值 (复刻C++版本的逻辑)
            palette.append((rgb_val, rgb_val, rgb_val, alpha_val))
        return palette
    
    @staticmethod
    def cluster_colors(image_data: np.ndarray, n_colors: int = 16) -> List[Tuple[int, int, int, int]]:
        """新版颜色聚类算法 (Lab空间+MiniBatchKMeans)"""
        from sklearn.cluster import MiniBatchKMeans
        from skimage.color import rgb2lab, lab2rgb
        
        # 重塑图像数据为像素数组
        pixels = image_data.reshape(-1, 4)
        
        # 移除完全透明的像素
        valid_pixels = pixels[pixels[:, 3] > 0]
        
        if len(valid_pixels) == 0:
            return PaletteManager.create_original_palette()
        
        # 如果有效像素太少，直接返回原始调色板
        if len(valid_pixels) < n_colors:
            return PaletteManager.create_original_palette()
        
        # 转换为Lab颜色空间 (保留Alpha通道)
        rgb_pixels = valid_pixels[:, :3].astype(np.float32) / 255.0
        lab_pixels = rgb2lab(rgb_pixels[..., :3].reshape(-1, 1, 3)).reshape(-1, 3)
        
        # 分离透明像素(alpha=0)和不透明像素
        transparent_mask = valid_pixels[:, 3] == 0
        opaque_pixels = valid_pixels[~transparent_mask]
        
        if len(opaque_pixels) == 0:
            # 如果全是透明像素，返回全透明调色板
            return [(0, 0, 0, 0)] * 16
            
        # 只对不透明像素进行聚类
        rgb_opaque = opaque_pixels[:, :3].astype(np.float32) / 255.0
        lab_opaque = rgb2lab(rgb_opaque[..., :3].reshape(-1, 1, 3)).reshape(-1, 3)
        
        # 使用MiniBatchKMeans聚类
        kmeans = MiniBatchKMeans(
            n_clusters=min(n_colors, len(lab_opaque)),
            init='k-means++',
            random_state=42,
            batch_size=2048,
            n_init=10
        )
        kmeans.fit(lab_opaque)
        
        # 转换回RGB空间
        lab_centers = kmeans.cluster_centers_[:, :3].reshape(-1, 1, 3)
        rgb_centers = (lab2rgb(lab_centers).reshape(-1, 3) * 255).astype(np.uint8)
        
        # 创建调色板(保留一个透明色槽)
        palette = []
        
        # 添加强制透明色
        palette.append((0, 0, 0, 0))
        
        # 合并RGB和固定Alpha值(255)
        palette_colors = np.column_stack((
            rgb_centers,
            np.full(len(rgb_centers), 255, dtype=np.uint8)
        ))
        
        # 按颜色出现频率排序
        _, counts = np.unique(kmeans.labels_, return_counts=True)
        sorted_indices = np.argsort(-counts)
        sorted_colors = palette_colors[sorted_indices]
        
        # 填充调色板(最多15个不透明色)
        for color in sorted_colors[:15]:
            palette.append(tuple(color))
        
        # 确保调色板有16种颜色
        while len(palette) < 16:
            palette.append((0, 0, 0, 0))  # 用透明色填充
        
        return palette[:16]

class PNG2CHKConverter:
    """PNG到CHK转换器主类"""
    
    def __init__(self):
        self.color_matcher = ColorMatcher()
        self.palette_manager = PaletteManager()
        self.use_clustering = False
        
    def load_image(self, image_path: str) -> np.ndarray:
        """加载PNG图像并转换为RGBA格式"""
        try:
            image = Image.open(image_path)
            
            # 转换为RGBA格式
            if image.mode != 'RGBA':
                image = image.convert('RGBA')
            
            # 转换为numpy数组
            image_data = np.array(image)
            
            logger.info(f"Loaded image: {image_path} - Size: {image.size} - Mode: {image.mode}")
            return image_data
            
        except Exception as e:
            logger.error(f"Failed to load image {image_path}: {e}")
            raise
    
    def process_image_data(self, image_data: np.ndarray) -> np.ndarray:
        """处理图像数据 - 优化后的向量化版本"""
        height, width, channels = image_data.shape
        
        if channels != 4:
            raise ValueError("Image must have RGBA channels")
        
        if self.use_clustering:
            # 使用聚类调色板进行颜色匹配
            palette = self.palette_manager.cluster_colors(image_data)
            processed_data = self._match_to_custom_palette(image_data, palette)
        else:
            # 提取R和A通道并展平
            rgb_values = image_data[:, :, 0].flatten()      # R通道
            alpha_values = image_data[:, :, 3].flatten()    # A通道
            
            # 使用向量化操作一次性匹配所有颜色
            color_indices = self.color_matcher.match_colors_vectorized(rgb_values, alpha_values)
            
            # 重塑为原始图像尺寸
            processed_data = color_indices.reshape((height, width)).astype(np.uint8)
        
        return processed_data
    
    def _match_to_custom_palette(self, image_data: np.ndarray, palette: List[Tuple[int, int, int, int]]) -> np.ndarray:
        """新版颜色匹配算法 (保留透明区域)"""
        from skimage.color import rgb2lab
        
        height, width, _ = image_data.shape
        pixels = image_data.reshape(-1, 4)
        
        # 识别透明像素(alpha=0)
        transparent_mask = pixels[:, 3] == 0
        
        # 只处理不透明像素
        opaque_pixels = pixels[~transparent_mask]
        
        if len(opaque_pixels) == 0:
            # 如果全是透明像素，返回全透明索引(0)
            return np.zeros((height, width), dtype=np.uint8)
            
        # 转换为Lab颜色空间(保护纯黑色)
        rgb_opaque = opaque_pixels[:, :3].astype(np.float32) / 255.0
        
        # 识别纯黑色像素(RGB=0,0,0)
        black_mask = np.all(rgb_opaque == 0, axis=1)
        
        # 对非黑色像素进行Lab转换
        lab_opaque = np.zeros_like(rgb_opaque)
        if np.any(~black_mask):
            lab_opaque[~black_mask] = rgb2lab(rgb_opaque[~black_mask][..., :3].reshape(-1, 1, 3)).reshape(-1, 3)
        
        # 将调色板转换为Lab空间(保护纯黑色)
        palette_array = np.array(palette, dtype=np.float32)
        rgb_palette = palette_array[:, :3] / 255.0
        
        # 识别调色板中的纯黑色
        palette_black_mask = np.all(rgb_palette == 0, axis=1)
        lab_palette = np.zeros_like(rgb_palette)
        if np.any(~palette_black_mask):
            lab_palette[~palette_black_mask] = rgb2lab(rgb_palette[~palette_black_mask][..., :3].reshape(-1, 1, 3)).reshape(-1, 3)
        
        # 计算Lab空间的距离(保护纯黑色)
        weighted_distances = np.full((len(lab_opaque), len(lab_palette)), np.inf)
        
        # 处理非黑色像素的匹配
        if np.any(~black_mask):
            lab_diff = lab_opaque[~black_mask][:, np.newaxis, :] - lab_palette[np.newaxis, :, :]
            
            # 加权距离计算 (L:1.0, a:1.2, b:1.2)
            weights = np.array([1.0, 1.2, 1.2])
            weighted_distances[~black_mask] = np.sqrt(np.sum((lab_diff**2) * weights, axis=2))
        
        # 处理纯黑色像素的匹配
        if np.any(black_mask) and np.any(palette_black_mask):
            # 纯黑色像素只能匹配到调色板中的纯黑色
            black_indices = np.where(palette_black_mask)[0]
            weighted_distances[black_mask[:, np.newaxis], black_indices] = 0
            
        # 找到最接近的颜色索引
        color_indices = np.argmin(weighted_distances, axis=1)
        
        # 构建最终结果(透明区域索引为0)
        result = np.zeros((height * width), dtype=np.uint8)
        
        # 确保透明区域不会被匹配到不透明颜色
        if len(color_indices) > 0:
            # 索引+1以跳过透明色槽(索引0)
            result[~transparent_mask] = color_indices + 1
        
        return result.reshape((height, width))
    
    def generate_preview(self, image_data: np.ndarray, processed_data: np.ndarray) -> np.ndarray:
        """生成预览图像"""
        height, width = processed_data.shape
        preview_data = np.zeros((height, width, 4), dtype=np.uint8)
        
        # 使用调色板生成预览图像
        if self.use_clustering:
            palette = self.palette_manager.cluster_colors(image_data)
        else:
            palette = self.palette_manager.create_original_palette()
        
        # 向量化操作生成预览图像
        for i, color in enumerate(palette):
            mask = processed_data == i
            preview_data[mask] = color
        
        return preview_data
    
    def convert_to_chk(self, image_path: str, output_path: str, use_clustering: bool = False) -> bool:
        """将PNG图像转换为CHK格式 - 优化后的向量化版本"""
        try:
            self.use_clustering = use_clustering
            
            # 加载图像
            image_data = self.load_image(image_path)
            height, width, _ = image_data.shape
            
            # 处理图像数据
            logger.info("开始处理图像数据...")
            processed_data = self.process_image_data(image_data)
            logger.info("图像数据处理完成")
            
            # 写入CHK文件
            with open(output_path, 'wb') as out_file:
                # 写入文件头
                out_file.write(CHKHeader.get_header())
                
                # 写入图像数据 - 优化后的向量化逻辑
                logger.info("开始写入图像数据...")
                
                # 计算尺寸块数（移除硬编码限制）
                rows_blocks = (height + 7) // 8
                cols_blocks = (width + 31) // 32
                total_blocks = rows_blocks * cols_blocks
                current_block = 0
                
                # 预分配输出缓冲区
                output_buffer = bytearray()
                
                for i in range(rows_blocks):
                    for j in range(cols_blocks):
                        current_block += 1
                        if current_block % 10 == 0:  # 减少日志输出频率
                            logger.info(f"处理进度: {current_block}/{total_blocks} 块")
                        
                        # 提取当前块的数据
                        y_start = 8 * i
                        y_end = min(8 * (i + 1), height)
                        x_start = 32 * j
                        x_end = min(32 * (j + 1), width)
                        
                        block_data = processed_data[y_start:y_end, x_start:x_end]
                        
                        # 处理块中的每一行
                        for row in block_data:
                            # 处理行中的每两个像素
                            for k in range(0, len(row) - 1, 2):
                                pixel1 = row[k] & 0x0F
                                pixel2 = (row[k + 1] & 0x0F) << 4
                                output_buffer.append(pixel1 | pixel2)
                
                # 一次性写入所有图像数据
                out_file.write(bytes(output_buffer))
                
                # 写入调色板
                logger.info("开始写入调色板...")
                if use_clustering:
                    palette = self.palette_manager.cluster_colors(image_data)
                else:
                    palette = self.palette_manager.create_original_palette()
                
                # 一次性写入调色板数据
                palette_data = bytearray()
                for color in palette:
                    palette_data.extend(color)
                out_file.write(bytes(palette_data))
                
                # 写入文件尾
                out_file.write(CHKTail.get_tail())
                logger.info("调色板和文件尾写入完成")
            
            logger.info(f"成功转换 {image_path} 到 {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"转换失败: {e}")
            return False