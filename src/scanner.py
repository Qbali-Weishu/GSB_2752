import os
import re
import hashlib
from datetime import datetime
from typing import List, Dict, Optional, Tuple
from pathlib import Path

from .config_manager import get_config, get_logger
from .cache_manager import CacheManager, get_cache_manager

logger = get_logger('doc_indexer.scanner')


class DocumentScanner:
    def __init__(
        self, 
        work_dir: str, 
        extensions: List[str] = None,
        config_path: Optional[str] = None,
        use_cache: bool = False,
        cache_manager: Optional[CacheManager] = None
    ):
        self.work_dir = os.path.abspath(work_dir)
        self.config = get_config(config_path)
        
        if extensions:
            self.extensions = [e.lower() for e in extensions]
        else:
            self.extensions = self.config.get_supported_extensions()
        
        self.use_cache = use_cache
        self.cache_manager = cache_manager
        self.documents = []
        self._scan_stats = {
            'total_files': 0,
            'cached_files': 0,
            'new_files': 0,
            'modified_files': 0,
            'error_files': 0
        }

    def scan(self) -> List[Dict]:
        if not os.path.exists(self.work_dir):
            error_msg = f"工作目录不存在: {self.work_dir}"
            logger.error(error_msg)
            raise FileNotFoundError(error_msg)
        
        if not os.path.isdir(self.work_dir):
            error_msg = f"路径不是目录: {self.work_dir}"
            logger.error(error_msg)
            raise NotADirectoryError(error_msg)
        
        logger.info(f"开始扫描目录: {self.work_dir}")
        logger.info(f"支持的扩展名: {', '.join(self.extensions)}")
        logger.info(f"使用缓存: {self.use_cache}")
        
        self.documents = []
        self._scan_stats = {
            'total_files': 0,
            'cached_files': 0,
            'new_files': 0,
            'modified_files': 0,
            'error_files': 0
        }
        
        if self.use_cache and self.cache_manager:
            self.cache_manager.cleanup_stale_entries(self.work_dir)
        
        for root, dirs, files in os.walk(self.work_dir):
            for filename in files:
                if self._is_supported_extension(filename):
                    file_path = os.path.join(root, filename)
                    self._scan_stats['total_files'] += 1
                    
                    try:
                        doc_info = self._process_file(file_path, filename)
                        if doc_info:
                            self.documents.append(doc_info)
                    except Exception as e:
                        self._scan_stats['error_files'] += 1
                        logger.error(f"处理文件失败 {file_path}: {str(e)}")
        
        logger.info(f"扫描完成: {len(self.documents)} 个文档")
        logger.info(f"扫描统计: 总数={self._scan_stats['total_files']}, "
                   f"缓存={self._scan_stats['cached_files']}, "
                   f"新增={self._scan_stats['new_files']}, "
                   f"修改={self._scan_stats['modified_files']}, "
                   f"错误={self._scan_stats['error_files']}")
        
        if self.use_cache and self.cache_manager:
            self.cache_manager.update_scan_stats(
                self._scan_stats['total_files'],
                self._scan_stats['cached_files']
            )
        
        return self.documents

    def _is_supported_extension(self, filename: str) -> bool:
        ext = os.path.splitext(filename)[1].lower()
        return ext in self.extensions

    def _process_file(self, file_path: str, filename: str) -> Optional[Dict]:
        if self.use_cache and self.cache_manager:
            if self.cache_manager.is_file_cached(file_path):
                cached_data = self.cache_manager.get_cached_data(file_path)
                if cached_data:
                    self._scan_stats['cached_files'] += 1
                    logger.debug(f"使用缓存: {file_path}")
                    return cached_data
            
            self._scan_stats['new_files'] += 1
            logger.debug(f"新文件/修改文件: {file_path}")
        
        doc_info = self._extract_document_info(file_path, filename)
        
        if doc_info and self.use_cache and self.cache_manager:
            self.cache_manager.update_cache(file_path, doc_info)
        
        return doc_info

    def _compute_content_hash(self, content: str) -> str:
        if not content:
            return ''
        return hashlib.md5(content.encode('utf-8')).hexdigest()

    def _extract_document_id(self, content: str) -> Optional[str]:
        patterns = [
            r'\[DOC_ID:\s*([a-zA-Z0-9_-]+)\]',
            r'doc_id:\s*([a-zA-Z0-9_-]+)',
            r'DOCUMENT_ID:\s*([a-zA-Z0-9_-]+)',
            r'<!--\s*doc_id:\s*([a-zA-Z0-9_-]+)\s*-->',
            r'#\s*DOC_ID:\s*([a-zA-Z0-9_-]+)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                return match.group(1)
        
        return None

    def _extract_document_info(self, file_path: str, filename: str) -> Optional[Dict]:
        try:
            file_ext = os.path.splitext(filename)[1].lower()
            
            content = self._read_file_content(file_path)
            content_hash = self._compute_content_hash(content)
            doc_id = self._extract_document_id(content)
            
            title = self._extract_title_from_content(content, filename)
            word_count = self._count_words_in_content(content)
            create_time, modify_time = self._get_file_times(file_path)
            
            doc_info = {
                'file_path': file_path,
                'filename': filename,
                'file_ext': file_ext,
                'title': title,
                'word_count': word_count,
                'create_time': create_time,
                'modify_time': modify_time,
                'month': modify_time.strftime('%Y-%m') if modify_time else None,
                'size': os.path.getsize(file_path),
                'content': content,
                'content_hash': content_hash,
                'doc_id': doc_id,
            }
            
            logger.debug(f"提取文档信息: {filename} - 字数: {word_count}, 内容哈希: {content_hash[:12]}...")
            return doc_info
            
        except Exception as e:
            logger.error(f"提取文档信息失败 {file_path}: {str(e)}")
            return None

    def _extract_title_from_content(self, content: str, filename: str) -> str:
        base_name = os.path.splitext(filename)[0]
        
        if base_name and base_name.strip():
            return base_name.strip()
        
        if content:
            lines = content.split('\n')
            for line in lines:
                line = line.strip()
                if line:
                    clean_line = re.sub(r'^#+\s*', '', line)
                    if clean_line:
                        return clean_line[:100]
        
        return base_name if base_name else "未命名文档"

    def _extract_title(self, file_path: str, filename: str) -> str:
        base_name = os.path.splitext(filename)[0]
        
        if base_name and base_name.strip():
            return base_name.strip()
        
        try:
            content = self._read_file_content(file_path)
            if content:
                lines = content.split('\n')
                for line in lines:
                    line = line.strip()
                    if line:
                        clean_line = re.sub(r'^#+\s*', '', line)
                        if clean_line:
                            return clean_line[:100]
        except Exception as e:
            logger.warning(f"从内容提取标题失败 {file_path}: {str(e)}")
        
        return base_name if base_name else "未命名文档"

    def _count_words(self, file_path: str, file_ext: str) -> int:
        try:
            content = self._read_file_content(file_path)
            if not content:
                return 0
            
            return self._count_words_in_content(content)
        except Exception as e:
            logger.error(f"字数统计失败 {file_path}: {str(e)}")
            return 0

    def _count_words_in_content(self, content: str) -> int:
        if not content:
            return 0
        
        count = 0
        in_english = False
        
        for char in content:
            if '\u4e00' <= char <= '\u9fff':
                count += 1
                in_english = False
            elif char.isalpha():
                if not in_english:
                    count += 1
                    in_english = True
            elif char.isdigit():
                continue
            else:
                in_english = False
        
        return count

    def _read_file_content(self, file_path: str) -> str:
        file_ext = os.path.splitext(file_path)[1].lower()
        
        if file_ext in ['.txt', '.md']:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    return f.read()
            except UnicodeDecodeError:
                try:
                    with open(file_path, 'r', encoding='gbk') as f:
                        return f.read()
                except Exception as e:
                    logger.warning(f"GBK编码读取失败 {file_path}: {str(e)}")
            except Exception as e:
                logger.error(f"读取文本文件失败 {file_path}: {str(e)}")
        
        elif file_ext == '.docx':
            try:
                from docx import Document
                doc = Document(file_path)
                return '\n'.join([paragraph.text for paragraph in doc.paragraphs])
            except ImportError:
                logger.warning(f"未安装python-docx，无法读取docx文件: {file_path}")
            except Exception as e:
                logger.error(f"读取docx文件失败 {file_path}: {str(e)}")
        
        elif file_ext == '.doc':
            try:
                import win32com.client
                word = win32com.client.Dispatch("Word.Application")
                word.visible = False
                doc = word.Documents.Open(os.path.abspath(file_path))
                content = doc.Content.Text
                doc.Close()
                word.Quit()
                return content
            except ImportError:
                logger.warning(f"未安装pywin32，无法读取doc文件: {file_path}")
            except Exception as e:
                logger.error(f"读取doc文件失败 {file_path}: {str(e)}")
        
        elif file_ext == '.pdf':
            try:
                import PyPDF2
                with open(file_path, 'rb') as f:
                    reader = PyPDF2.PdfReader(f)
                    content = []
                    for page in reader.pages:
                        content.append(page.extract_text())
                    return '\n'.join(content)
            except ImportError:
                logger.warning(f"未安装PyPDF2，无法读取pdf文件: {file_path}")
            except Exception as e:
                logger.error(f"读取pdf文件失败 {file_path}: {str(e)}")
        
        return ""

    def _get_file_times(self, file_path: str) -> Tuple[Optional[datetime], Optional[datetime]]:
        try:
            stat = os.stat(file_path)
            
            modify_time = datetime.fromtimestamp(stat.st_mtime)
            
            create_time = None
            try:
                if os.name == 'nt':
                    create_time = datetime.fromtimestamp(stat.st_ctime)
                else:
                    try:
                        create_time = datetime.fromtimestamp(stat.st_birthtime)
                    except AttributeError:
                        create_time = modify_time
            except Exception as e:
                logger.debug(f"获取创建时间失败，使用修改时间: {str(e)}")
                create_time = modify_time
            
            return create_time, modify_time
            
        except Exception as e:
            logger.error(f"获取文件时间失败 {file_path}: {str(e)}")
            return None, None

    def get_documents(self) -> List[Dict]:
        return self.documents

    def get_document_count(self) -> int:
        return len(self.documents)

    def get_total_word_count(self) -> int:
        return sum(doc.get('word_count', 0) for doc in self.documents)

    def get_scan_stats(self) -> Dict:
        return self._scan_stats.copy()

    def clear_cache(self):
        if self.cache_manager:
            self.cache_manager.clear_cache()
            logger.info("缓存已清空")
