import os
import json
import hashlib
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path

from .config_manager import get_logger, get_config, ConfigurationManager

logger = get_logger('doc_indexer.cache')

ALGORITHM_VERSION = '2.0.0'


class CacheManager:
    def __init__(self, cache_dir: Optional[str] = None, cache_file: Optional[str] = None, config: Optional[ConfigurationManager] = None):
        self.config = config or get_config()
        
        if cache_file:
            self.cache_file = cache_file
        else:
            if cache_dir:
                self.cache_dir = cache_dir
            else:
                self.cache_dir = os.path.join(os.getcwd(), '.doc_indexer_cache')
            
            self.cache_file = os.path.join(self.cache_dir, 'scan_cache.json')
        
        self._ensure_cache_dir()
        self._cache_data = self._load_cache()
        
        self._check_version_compatibility()

    def _compute_config_hash(self) -> str:
        categories = self.config.get_categories()
        stop_words = self.config.get_stop_words()
        
        config_str = json.dumps({
            'categories': categories,
            'stop_words': sorted(list(stop_words)),
            'supported_extensions': self.config.get_supported_extensions(),
        }, ensure_ascii=True, sort_keys=True)
        
        return hashlib.md5(config_str.encode('utf-8')).hexdigest()

    def _check_version_compatibility(self):
        cached_alg_version = self._cache_data.get('algorithm_version', '')
        cached_config_hash = self._cache_data.get('config_hash', '')
        
        current_alg_version = ALGORITHM_VERSION
        current_config_hash = self._compute_config_hash()
        
        if cached_alg_version != current_alg_version:
            logger.info(f"算法版本不匹配: 缓存版本={cached_alg_version}, 当前版本={current_alg_version}")
            logger.info("自动清空缓存...")
            self.clear_cache()
            return
        
        if cached_config_hash != current_config_hash:
            logger.info(f"配置版本不匹配: 配置已更改")
            logger.info("自动清空缓存...")
            self.clear_cache()
            return
        
        logger.info(f"缓存版本检查通过: 算法版本={current_alg_version}, 配置哈希={current_config_hash[:12]}...")

    def _ensure_cache_dir(self):
        cache_dir = os.path.dirname(self.cache_file)
        if cache_dir and not os.path.exists(cache_dir):
            os.makedirs(cache_dir, exist_ok=True)
            logger.info(f"创建缓存目录: {cache_dir}")

    def _create_empty_cache(self) -> Dict[str, Any]:
        return {
            'version': '1.0',
            'algorithm_version': ALGORITHM_VERSION,
            'config_hash': self._compute_config_hash(),
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat(),
            'files': {},
            'stats': {
                'total_scanned': 0,
                'total_cached': 0,
                'last_scan_time': None
            }
        }

    def _load_cache(self) -> Dict[str, Any]:
        if not os.path.exists(self.cache_file):
            return self._create_empty_cache()
        
        try:
            with open(self.cache_file, 'r', encoding='utf-8') as f:
                cache = json.load(f)
            
            if 'files' not in cache:
                cache['files'] = {}
            
            if 'stats' not in cache:
                cache['stats'] = {
                    'total_scanned': 0,
                    'total_cached': 0,
                    'last_scan_time': None
                }
            
            return self._deserialize_datetime(cache)
            
        except Exception as e:
            logger.warning(f"加载缓存失败，使用空缓存: {str(e)}")
            return self._create_empty_cache()

    def _serialize_datetime(self, data: Any) -> Any:
        if isinstance(data, datetime):
            return data.isoformat()
        elif isinstance(data, dict):
            return {k: self._serialize_datetime(v) for k, v in data.items()}
        elif isinstance(data, list):
            return [self._serialize_datetime(item) for item in data]
        else:
            return data

    def _deserialize_datetime(self, data: Any) -> Any:
        if isinstance(data, str):
            try:
                return datetime.fromisoformat(data)
            except ValueError:
                return data
        elif isinstance(data, dict):
            return {k: self._deserialize_datetime(v) for k, v in data.items()}
        elif isinstance(data, list):
            return [self._deserialize_datetime(item) for item in data]
        else:
            return data

    def _save_cache(self):
        try:
            self._cache_data['updated_at'] = datetime.now().isoformat()
            self._cache_data['algorithm_version'] = ALGORITHM_VERSION
            self._cache_data['config_hash'] = self._compute_config_hash()
            
            serialized_data = self._serialize_datetime(self._cache_data)
            
            with open(self.cache_file, 'w', encoding='utf-8') as f:
                json.dump(serialized_data, f, ensure_ascii=False, indent=2)
            
            logger.debug(f"缓存已保存到: {self.cache_file}")
            
        except Exception as e:
            logger.error(f"保存缓存失败: {str(e)}")

    def _get_file_info(self, file_path: str) -> Optional[Dict[str, Any]]:
        if not os.path.exists(file_path):
            return None
        
        try:
            stat = os.stat(file_path)
            return {
                'path': file_path,
                'size': stat.st_size,
                'mtime': stat.st_mtime,
                'ctime': stat.st_ctime,
            }
        except Exception as e:
            logger.warning(f"获取文件信息失败 {file_path}: {str(e)}")
            return None

    def _compute_file_hash(self, file_path: str) -> str:
        try:
            hasher = hashlib.md5()
            
            stat = os.stat(file_path)
            hasher.update(f"{stat.st_size}{stat.st_mtime}".encode('utf-8'))
            
            return hasher.hexdigest()
        except Exception as e:
            logger.warning(f"计算文件哈希失败 {file_path}: {str(e)}")
            return ''

    def is_file_cached(self, file_path: str) -> bool:
        abs_path = os.path.abspath(file_path)
        
        if abs_path not in self._cache_data['files']:
            return False
        
        cached = self._cache_data['files'][abs_path]
        current_info = self._get_file_info(abs_path)
        
        if not current_info:
            return False
        
        if cached.get('size') != current_info['size']:
            return False
        
        if abs(cached.get('mtime', 0) - current_info['mtime']) > 1:
            return False
        
        return True

    def get_cached_data(self, file_path: str) -> Optional[Dict[str, Any]]:
        abs_path = os.path.abspath(file_path)
        
        if not self.is_file_cached(abs_path):
            return None
        
        return self._cache_data['files'][abs_path].get('data')

    def update_cache(self, file_path: str, document_data: Dict[str, Any]):
        abs_path = os.path.abspath(file_path)
        file_info = self._get_file_info(abs_path)
        
        if not file_info:
            logger.warning(f"无法更新缓存，文件不存在: {file_path}")
            return
        
        self._cache_data['files'][abs_path] = {
            'path': abs_path,
            'filename': os.path.basename(file_path),
            'size': file_info['size'],
            'mtime': file_info['mtime'],
            'ctime': file_info['ctime'],
            'cached_at': datetime.now().isoformat(),
            'data': document_data
        }
        
        self._save_cache()

    def batch_update_cache(self, documents: List[Dict[str, Any]]):
        for doc in documents:
            file_path = doc.get('file_path')
            if file_path:
                abs_path = os.path.abspath(file_path)
                file_info = self._get_file_info(abs_path)
                
                if file_info:
                    self._cache_data['files'][abs_path] = {
                        'path': abs_path,
                        'filename': os.path.basename(file_path),
                        'size': file_info['size'],
                        'mtime': file_info['mtime'],
                        'ctime': file_info['ctime'],
                        'cached_at': datetime.now().isoformat(),
                        'data': doc
                    }
        
        self._save_cache()
        logger.info(f"批量更新缓存，共 {len(documents)} 个文档")

    def remove_from_cache(self, file_path: str):
        abs_path = os.path.abspath(file_path)
        
        if abs_path in self._cache_data['files']:
            del self._cache_data['files'][abs_path]
            self._save_cache()
            logger.info(f"从缓存中移除: {file_path}")

    def clear_cache(self):
        self._cache_data = {
            'version': '1.0',
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat(),
            'files': {},
            'stats': {
                'total_scanned': 0,
                'total_cached': 0,
                'last_scan_time': None
            }
        }
        
        if os.path.exists(self.cache_file):
            try:
                os.remove(self.cache_file)
                logger.info(f"已删除缓存文件: {self.cache_file}")
            except Exception as e:
                logger.warning(f"删除缓存文件失败: {str(e)}")
        
        logger.info("缓存已清空")

    def get_cache_stats(self) -> Dict[str, Any]:
        files = self._cache_data.get('files', {})
        
        return {
            'cache_file': self.cache_file,
            'total_cached_files': len(files),
            'created_at': self._cache_data.get('created_at'),
            'updated_at': self._cache_data.get('updated_at'),
            'version': self._cache_data.get('version'),
            'total_size_bytes': sum(f.get('size', 0) for f in files.values()),
            'stats': self._cache_data.get('stats', {})
        }

    def update_scan_stats(self, total_scanned: int, total_cached: int):
        self._cache_data['stats']['total_scanned'] = total_scanned
        self._cache_data['stats']['total_cached'] = total_cached
        self._cache_data['stats']['last_scan_time'] = datetime.now().isoformat()
        self._save_cache()

    def get_all_cached_files(self) -> List[str]:
        return list(self._cache_data.get('files', {}).keys())

    def cleanup_stale_entries(self, work_dir: str) -> int:
        abs_work_dir = os.path.abspath(work_dir)
        files = self._cache_data.get('files', {})
        
        removed_count = 0
        keys_to_remove = []
        
        for path in files.keys():
            if not path.startswith(abs_work_dir) or not os.path.exists(path):
                keys_to_remove.append(path)
        
        for key in keys_to_remove:
            del self._cache_data['files'][key]
            removed_count += 1
        
        if removed_count > 0:
            self._save_cache()
            logger.info(f"清理了 {removed_count} 个过期缓存条目")
        
        return removed_count


_cache_manager_instance = None

def get_cache_manager(cache_dir: Optional[str] = None, cache_file: Optional[str] = None) -> CacheManager:
    global _cache_manager_instance
    if _cache_manager_instance is None or cache_dir is not None or cache_file is not None:
        _cache_manager_instance = CacheManager(cache_dir, cache_file)
    return _cache_manager_instance
