import os
import re
from datetime import datetime
from typing import List, Dict, Optional
from pathlib import Path

from .config import SUPPORTED_EXTENSIONS


class DocumentScanner:
    def __init__(self, work_dir: str, extensions: List[str] = None):
        self.work_dir = work_dir
        self.extensions = extensions if extensions else SUPPORTED_EXTENSIONS
        self.documents = []

    def scan(self) -> List[Dict]:
        if not os.path.exists(self.work_dir):
            raise FileNotFoundError(f"工作目录不存在: {self.work_dir}")
        
        self.documents = []
        for root, dirs, files in os.walk(self.work_dir):
            for file in files:
                file_path = os.path.join(root, file)
                if self._is_supported_extension(file):
                    doc_info = self._extract_document_info(file_path)
                    if doc_info:
                        self.documents.append(doc_info)
        
        return self.documents

    def _is_supported_extension(self, filename: str) -> bool:
        ext = os.path.splitext(filename)[1].lower()
        return ext in self.extensions

    def _extract_document_info(self, file_path: str) -> Optional[Dict]:
        try:
            filename = os.path.basename(file_path)
            file_ext = os.path.splitext(filename)[1].lower()
            
            title = self._extract_title(file_path, filename)
            word_count = self._count_words(file_path, file_ext)
            modify_date = self._get_modify_date(file_path)
            
            return {
                'file_path': file_path,
                'filename': filename,
                'file_ext': file_ext,
                'title': title,
                'word_count': word_count,
                'create_date': modify_date,
                'month': modify_date.strftime('%Y-%m') if modify_date else None,
                'size': os.path.getsize(file_path)
            }
        except Exception as e:
            print(f"警告: 无法处理文件 {file_path}: {str(e)}")
            return None

    def _extract_title(self, file_path: str, filename: str) -> str:
        base_name = os.path.splitext(filename)[0]
        
        if base_name:
            return base_name
        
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
        except:
            pass
        
        return base_name if base_name else "未命名文档"

    def _count_words(self, file_path: str, file_ext: str) -> int:
        try:
            content = self._read_file_content(file_path)
            if not content:
                return 0
            
            return self._count_words_in_content(content)
        except:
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
                except:
                    pass
            except:
                pass
        
        elif file_ext == '.docx':
            try:
                from docx import Document
                doc = Document(file_path)
                return '\n'.join([paragraph.text for paragraph in doc.paragraphs])
            except:
                pass
        
        elif file_ext == '.doc':
            try:
                import win32com.client
                word = win32com.client.Dispatch("Word.Application")
                word.visible = False
                doc = word.Documents.Open(file_path)
                content = doc.Content.Text
                doc.Close()
                word.Quit()
                return content
            except:
                pass
        
        elif file_ext == '.pdf':
            try:
                import PyPDF2
                with open(file_path, 'rb') as f:
                    reader = PyPDF2.PdfReader(f)
                    content = []
                    for page in reader.pages:
                        content.append(page.extract_text())
                    return '\n'.join(content)
            except:
                pass
        
        return ""

    def _get_modify_date(self, file_path: str) -> Optional[datetime]:
        try:
            timestamp = os.path.getmtime(file_path)
            return datetime.fromtimestamp(timestamp)
        except:
            return None

    def get_documents(self) -> List[Dict]:
        return self.documents

    def get_document_count(self) -> int:
        return len(self.documents)

    def get_total_word_count(self) -> int:
        return sum(doc.get('word_count', 0) for doc in self.documents)
