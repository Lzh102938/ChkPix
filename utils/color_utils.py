"""
颜色处理工具模块
提供颜色空间转换和颜色处理功能
"""

import numpy as np
from typing import Tuple, List
import colorsys

class ColorUtils:
    """颜色处理工具类"""
    
    @staticmethod
    def rgb_to_hsv(rgb: Tuple[int, int, int]) -> Tuple[float, float, float]:
        """RGB转HSV"""
        r, g, b = [x / 255.0 for x in rgb]
        h, s, v = colorsys.rgb_to_hsv(r, g, b)
        return h * 360, s, v
    
    @staticmethod
    def hsv_to_rgb(hsv: Tuple[float, float, float]) -> Tuple[int, int, int]:
        """HSV转RGB"""
        h, s, v = hsv
        h = h / 360.0
        r, g, b = colorsys.hsv_to_rgb(h, s, v)
        return int(r * 255), int(g * 255), int(b * 255)
    
    @staticmethod
    def rgb_to_lab(rgb: Tuple[int, int, int]) -> Tuple[float, float, float]:
        """RGB转Lab颜色空间"""
        # 简化的Lab转换，实际应用中应使用更精确的算法
        r, g, b = [x / 255.0 for x in rgb]
        
        # 转换为XYZ
        def gamma_correct(c):
            if c > 0.04045:
                return pow((c + 0.055) / 1.055, 2.4)
            return c / 12.92
        
        r = gamma_correct(r)
        g = gamma_correct(g)
        b = gamma_correct(b)
        
        # 转换为XYZ
        x = r * 0.4124564 + g * 0.3575761 + b * 0.1804375
        y = r * 0.2126729 + g * 0.7151522 + b * 0.0721750
        z = r * 0.0193339 + g * 0.1191920 + b * 0.9503041
        
        # 转换为Lab
        x = x / 0.95047
        y = y / 1.00000
        z = z / 1.08883
        
        def f(t):
            if t > 0.008856:
                return pow(t, 1/3)
            return (7.787 * t) + (16/116)
        
        fx = f(x)
        fy = f(y)
        fz = f(z)
        
        L = (116 * fy) - 16
        a = 500 * (fx - fy)
        b = 200 * (fy - fz)
        
        return L, a, b
    
    @staticmethod
    def calculate_color_distance(rgb1: Tuple[int, int, int], rgb2: Tuple[int, int, int]) -> float:
        """计算两个RGB颜色之间的欧氏距离"""
        return np.sqrt(sum((a - b) ** 2 for a, b in zip(rgb1, rgb2)))
    
    @staticmethod
    def calculate_lab_distance(lab1: Tuple[float, float, float], lab2: Tuple[float, float, float]) -> float:
        """计算两个Lab颜色之间的欧氏距离"""
        return np.sqrt(sum((a - b) ** 2 for a, b in zip(lab1, lab2)))
    
    @staticmethod
    def get_dominant_colors(image_data: np.ndarray, n_colors: int = 5) -> List[Tuple[int, int, int, int]]:
        """获取图像的主要颜色"""
        # 重塑图像数据
        pixels = image_data.reshape(-1, 4)
        
        # 移除透明像素
        valid_pixels = pixels[pixels[:, 3] > 0]
        
        if len(valid_pixels) == 0:
            return []
        
        # 使用K-means聚类找到主要颜色
        from sklearn.cluster import KMeans
        kmeans = KMeans(n_clusters=min(n_colors, len(valid_pixels)), random_state=42)
        kmeans.fit(valid_pixels)
        
        # 获取聚类中心
        colors = kmeans.cluster_centers_.astype(int)
        
        # 转换为RGBA元组
        return [tuple(color) for color in colors]
    
    @staticmethod
    def create_color_palette(colors: List[Tuple[int, int, int, int]], size: int = 16) -> List[Tuple[int, int, int, int]]:
        """创建颜色调色板"""
        if len(colors) >= size:
            return colors[:size]
        
        # 如果颜色不够，使用插值生成更多颜色
        palette = colors.copy()
        
        while len(palette) < size:
            # 在现有颜色之间插值
            new_colors = []
            for i in range(len(palette)):
                for j in range(i + 1, len(palette)):
                    if len(palette) + len(new_colors) >= size:
                        break
                    
                    # 线性插值生成新颜色
                    color1 = np.array(palette[i])
                    color2 = np.array(palette[j])
                    new_color = tuple(((color1 + color2) // 2).astype(int))
                    new_colors.append(new_color)
                
                if len(palette) + len(new_colors) >= size:
                    break
            
            # 添加新颜色到调色板
            palette.extend(new_colors[:size - len(palette)])
            
            # 如果没有生成新颜色，使用随机颜色
            if len(new_colors) == 0:
                import random
                while len(palette) < size:
                    random_color = (
                        random.randint(0, 255),
                        random.randint(0, 255),
                        random.randint(0, 255),
                        255
                    )
                    if random_color not in palette:
                        palette.append(random_color)
        
        return palette
    
    @staticmethod
    def apply_gamma_correction(rgb: Tuple[int, int, int], gamma: float = 2.2) -> Tuple[int, int, int]:
        """应用伽马校正"""
        r, g, b = [pow(x / 255.0, 1.0 / gamma) * 255 for x in rgb]
        return int(r), int(g), int(b)
    
    @staticmethod
    def calculate_luminance(rgb: Tuple[int, int, int]) -> float:
        """计算相对亮度"""
        r, g, b = [x / 255.0 for x in rgb]
        
        # 应用伽马校正
        r = pow(r, 2.2) if r > 0.04045 else r / 12.92
        g = pow(g, 2.2) if g > 0.04045 else g / 12.92
        b = pow(b, 2.2) if b > 0.04045 else b / 12.92
        
        # 计算亮度
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
    
    @staticmethod
    def is_dark_color(rgb: Tuple[int, int, int], threshold: float = 0.5) -> bool:
        """判断颜色是否为深色"""
        luminance = ColorUtils.calculate_luminance(rgb)
        return luminance < threshold
    
    @staticmethod
    def get_contrast_color(rgb: Tuple[int, int, int]) -> Tuple[int, int, int]:
        """获取对比色"""
        luminance = ColorUtils.calculate_luminance(rgb)
        return (255, 255, 255) if luminance < 0.5 else (0, 0, 0)
    
    @staticmethod
    def blend_colors(color1: Tuple[int, int, int, int], color2: Tuple[int, int, int, int], alpha: float = 0.5) -> Tuple[int, int, int]:
        """混合两种颜色"""
        r1, g1, b1, a1 = color1
        r2, g2, b2, a2 = color2
        
        # 标准化alpha值
        a1 = a1 / 255.0
        a2 = a2 / 255.0
        
        # 计算混合结果
        out_alpha = a1 + a2 * (1 - a1)
        if out_alpha == 0:
            return (0, 0, 0)
        
        r = (r1 * a1 + r2 * a2 * (1 - a1)) / out_alpha
        g = (g1 * a1 + g2 * a2 * (1 - a1)) / out_alpha
        b = (b1 * a1 + b2 * a2 * (1 - a1)) / out_alpha
        
        return int(r), int(g), int(b)