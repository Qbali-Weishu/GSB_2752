import csv
import os
from typing import List, Dict, Optional
from datetime import datetime

from .config_manager import get_config, get_logger

logger = get_logger('doc_indexer.indexer')


class IndexGenerator:
    def __init__(self, output_config: Dict = None, config_path: str = None):
        self.config = get_config(config_path)
        if output_config:
            self.output_config = output_config
        else:
            self.output_config = self.config.get('output', {
                'index_file': '稿件索引表.csv',
                'stats_file': '产出统计报告.txt',
                'encoding': 'utf-8',
                'delimiter': ',',
                'quotechar': '"'
            })

    def generate_index(self, documents: List[Dict], output_path: str = None) -> str:
        if not documents:
            raise ValueError("没有文档可生成索引")
        
        if output_path is None:
            output_path = os.path.join(os.getcwd(), self.output_config['index_file'])
        
        self._ensure_output_directory(output_path)
        
        sorted_docs = sorted(documents, key=lambda x: x.get('modify_time', x.get('create_time', datetime.min)), reverse=True)
        
        fieldnames = [
            '序号', '文件名', '标题', '分类', '标签', '字数', 
            '创建日期', '修改日期', '月份', '文件格式', '文件大小', '文件路径'
        ]
        
        with open(output_path, 'w', newline='', encoding=self.output_config['encoding']) as csvfile:
            writer = csv.DictWriter(
                csvfile, 
                fieldnames=fieldnames,
                delimiter=self.output_config['delimiter'],
                quotechar=self.output_config['quotechar'],
                quoting=csv.QUOTE_MINIMAL
            )
            
            writer.writeheader()
            
            for idx, doc in enumerate(sorted_docs, 1):
                create_time = doc.get('create_time')
                modify_time = doc.get('modify_time')
                create_time_str = create_time.strftime('%Y-%m-%d %H:%M:%S') if create_time else ''
                modify_time_str = modify_time.strftime('%Y-%m-%d %H:%M:%S') if modify_time else ''
                
                row = {
                    '序号': idx,
                    '文件名': doc.get('filename', ''),
                    '标题': doc.get('title', ''),
                    '分类': doc.get('category', '未分类'),
                    '标签': ', '.join(doc.get('tags', [])),
                    '字数': doc.get('word_count', 0),
                    '创建日期': create_time_str,
                    '修改日期': modify_time_str,
                    '月份': doc.get('month', ''),
                    '文件格式': doc.get('file_ext', '').upper().lstrip('.'),
                    '文件大小': self._format_file_size(doc.get('size', 0)),
                    '文件路径': doc.get('file_path', '')
                }
                
                writer.writerow(row)
        
        logger.info(f"索引表已生成: {output_path}")
        return output_path

    def generate_excel_index(self, documents: List[Dict], output_path: str = None) -> str:
        if not documents:
            raise ValueError("没有文档可生成索引")
        
        if output_path is None:
            base_name = os.path.splitext(self.output_config['index_file'])[0]
            output_path = os.path.join(os.getcwd(), f"{base_name}.xlsx")
        
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
            from openpyxl.utils.dataframe import dataframe_to_rows
            import pandas as pd
        except ImportError:
            raise ImportError("请安装 openpyxl 和 pandas 以支持Excel格式输出")
        
        sorted_docs = sorted(documents, key=lambda x: x.get('modify_time', x.get('create_time', datetime.min)), reverse=True)
        
        data = []
        for idx, doc in enumerate(sorted_docs, 1):
            create_time = doc.get('create_time')
            modify_time = doc.get('modify_time')
            create_time_str = create_time.strftime('%Y-%m-%d %H:%M:%S') if create_time else ''
            modify_time_str = modify_time.strftime('%Y-%m-%d %H:%M:%S') if modify_time else ''
            
            data.append({
                '序号': idx,
                '文件名': doc.get('filename', ''),
                '标题': doc.get('title', ''),
                '分类': doc.get('category', '未分类'),
                '标签': ', '.join(doc.get('tags', [])),
                '字数': doc.get('word_count', 0),
                '创建日期': create_time_str,
                '修改日期': modify_time_str,
                '月份': doc.get('month', ''),
                '文件格式': doc.get('file_ext', '').upper().lstrip('.'),
                '文件大小': self._format_file_size(doc.get('size', 0)),
                '文件路径': doc.get('file_path', '')
            })
        
        df = pd.DataFrame(data)
        
        wb = Workbook()
        ws = wb.active
        ws.title = "稿件索引表"
        
        header_font = Font(bold=True, size=12, color="FFFFFF")
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center")
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        for col_idx, col_name in enumerate(df.columns, 1):
            cell = ws.cell(row=1, column=col_idx, value=col_name)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = thin_border
        
        for row_idx, row_data in enumerate(df.values, 2):
            for col_idx, value in enumerate(row_data, 1):
                cell = ws.cell(row=row_idx, column=col_idx, value=value)
                cell.border = thin_border
                
                if col_idx == 6:
                    cell.alignment = Alignment(horizontal="right")
        
        for column in ws.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width
        
        ws.freeze_panes = 'A2'
        
        wb.save(output_path)
        
        logger.info(f"Excel索引表已生成: {output_path}")
        return output_path

    def _ensure_output_directory(self, file_path: str):
        directory = os.path.dirname(file_path)
        if directory and not os.path.exists(directory):
            os.makedirs(directory, exist_ok=True)

    def _format_file_size(self, size_bytes: int) -> str:
        if size_bytes < 1024:
            return f"{size_bytes} B"
        elif size_bytes < 1024 * 1024:
            return f"{size_bytes / 1024:.2f} KB"
        elif size_bytes < 1024 * 1024 * 1024:
            return f"{size_bytes / (1024 * 1024):.2f} MB"
        else:
            return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"

    def get_index_summary(self, documents: List[Dict]) -> Dict:
        if not documents:
            return {
                'total_documents': 0,
                'total_words': 0,
                'categories': {},
                'months': {}
            }
        
        total_words = sum(doc.get('word_count', 0) for doc in documents)
        
        categories = {}
        for doc in documents:
            category = doc.get('category', '未分类')
            if category not in categories:
                categories[category] = {'count': 0, 'words': 0}
            categories[category]['count'] += 1
            categories[category]['words'] += doc.get('word_count', 0)
        
        months = {}
        for doc in documents:
            month = doc.get('month', '未知')
            if month not in months:
                months[month] = {'count': 0, 'words': 0}
            months[month]['count'] += 1
            months[month]['words'] += doc.get('word_count', 0)
        
        return {
            'total_documents': len(documents),
            'total_words': total_words,
            'categories': categories,
            'months': months
        }
