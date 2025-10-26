"""
文件处理工具模块
提供文件操作和路径处理功能
"""

import os
import shutil
import hashlib
from typing import List, Optional
from pathlib import Path

class FileUtils:
    """文件处理工具类"""
    
    @staticmethod
    def get_file_hash(file_path: str, algorithm: str = 'md5') -> Optional[str]:
        """计算文件哈希值"""
        if not os.path.exists(file_path):
            return None
        
        try:
            hash_obj = hashlib.new(algorithm)
            with open(file_path, 'rb') as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_obj.update(chunk)
            return hash_obj.hexdigest()
        except Exception:
            return None
    
    @staticmethod
    def get_unique_filename(file_path: str) -> str:
        """获取唯一的文件名（如果文件已存在则添加数字后缀）"""
        if not os.path.exists(file_path):
            return file_path
        
        base_path, ext = os.path.splitext(file_path)
        counter = 1
        
        while True:
            new_path = f"{base_path}_{counter}{ext}"
            if not os.path.exists(new_path):
                return new_path
            counter += 1
    
    @staticmethod
    def copy_file(src: str, dst: str, overwrite: bool = False) -> bool:
        """复制文件"""
        try:
            if not os.path.exists(src):
                return False
            
            if os.path.exists(dst) and not overwrite:
                return False
            
            shutil.copy2(src, dst)
            return True
        except Exception:
            return False
    
    @staticmethod
    def move_file(src: str, dst: str, overwrite: bool = False) -> bool:
        """移动文件"""
        try:
            if not os.path.exists(src):
                return False
            
            if os.path.exists(dst) and not overwrite:
                return False
            
            shutil.move(src, dst)
            return True
        except Exception:
            return False
    
    @staticmethod
    def get_file_list(directory: str, extensions: Optional[List[str]] = None, recursive: bool = False) -> List[str]:
        """获取文件列表"""
        file_list: List[str] = []
        
        try:
            if recursive:
                for root, dirs, files in os.walk(directory):
                    for file in files:
                        if extensions is None or any(file.lower().endswith(ext.lower()) for ext in extensions):
                            file_list.append(os.path.join(root, file))
            else:
                with os.scandir(directory) as entries:
                    for entry in entries:
                        if entry.is_file():
                            if extensions is None or any(entry.name.lower().endswith(ext.lower()) for ext in extensions):
                                file_list.append(entry.path)
            
            return file_list
        except Exception:
            return file_list
    
    @staticmethod
    def get_file_size(file_path: str) -> int:
        """获取文件大小（字节）"""
        try:
            return os.path.getsize(file_path)
        except Exception:
            return 0
    
    @staticmethod
    def format_file_size(size_bytes: int) -> str:
        """格式化文件大小显示"""
        if size_bytes == 0:
            return "0 B"
        
        size_names = ["B", "KB", "MB", "GB", "TB"]
        i = 0
        size_float = float(size_bytes)
        while size_float >= 1024.0 and i < len(size_names) - 1:
            size_float /= 1024.0
            i += 1
        
        return f"{size_float:.1f} {size_names[i]}"
    
    @staticmethod
    def create_backup(file_path: str, backup_dir: Optional[str] = None) -> Optional[str]:
        """创建文件备份"""
        if not os.path.exists(file_path):
            return None
        
        try:
            if backup_dir is None:
                backup_dir = os.path.dirname(file_path)
            
            if not os.path.exists(backup_dir):
                os.makedirs(backup_dir)
            
            filename = os.path.basename(file_path)
            name, ext = os.path.splitext(filename)
            backup_filename = f"{name}_backup_{int(os.path.getctime(file_path))}{ext}"
            backup_path = os.path.join(backup_dir, backup_filename)
            
            shutil.copy2(file_path, backup_path)
            return backup_path
        except Exception:
            return None
    
    @staticmethod
    def safe_delete(file_path: str) -> bool:
        """安全删除文件"""
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                return True
            return False
        except Exception:
            return False
    
    @staticmethod
    def ensure_directory(directory: str) -> bool:
        """确保目录存在"""
        try:
            os.makedirs(directory, exist_ok=True)
            return True
        except Exception:
            return False
    
    @staticmethod
    def get_relative_path(file_path: str, base_path: str) -> str:
        """获取相对于基础路径的相对路径"""
        try:
            return os.path.relpath(file_path, base_path)
        except Exception:
            return file_path
    
    @staticmethod
    def compare_files(file1: str, file2: str) -> bool:
        """比较两个文件是否相同"""
        if not (os.path.exists(file1) and os.path.exists(file2)):
            return False
        
        if os.path.getsize(file1) != os.path.getsize(file2):
            return False
        
        return FileUtils.get_file_hash(file1) == FileUtils.get_file_hash(file2)