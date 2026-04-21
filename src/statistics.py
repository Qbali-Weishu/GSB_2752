import os
from typing import List, Dict, Optional, Tuple
from datetime import datetime
from collections import defaultdict

from .config_manager import get_config, get_logger

logger = get_logger('doc_indexer.statistics')


class StatisticsReporter:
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

    def generate_statistics(self, documents: List[Dict], output_path: str = None) -> str:
        if not documents:
            raise ValueError("没有文档可生成统计")
        
        if output_path is None:
            output_path = os.path.join(os.getcwd(), self.output_config['stats_file'])
        
        self._ensure_output_directory(output_path)
        
        monthly_stats = self._calculate_monthly_stats(documents)
        category_stats = self._calculate_category_stats(documents)
        monthly_category_stats = self._calculate_monthly_category_stats(documents)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(self._generate_statistics_text(
                documents, monthly_stats, category_stats, monthly_category_stats
            ))
        
        return output_path

    def _calculate_monthly_stats(self, documents: List[Dict]) -> Dict[str, Dict]:
        monthly_stats = defaultdict(lambda: {'count': 0, 'words': 0})
        
        for doc in documents:
            month = doc.get('month', '未知')
            monthly_stats[month]['count'] += 1
            monthly_stats[month]['words'] += doc.get('word_count', 0)
        
        sorted_months = sorted(monthly_stats.keys(), reverse=True)
        return {month: monthly_stats[month] for month in sorted_months}

    def _calculate_category_stats(self, documents: List[Dict]) -> Dict[str, Dict]:
        category_stats = defaultdict(lambda: {'count': 0, 'words': 0})
        
        for doc in documents:
            category = doc.get('category', '未分类')
            category_stats[category]['count'] += 1
            category_stats[category]['words'] += doc.get('word_count', 0)
        
        sorted_categories = sorted(
            category_stats.keys(), 
            key=lambda x: category_stats[x]['count'], 
            reverse=True
        )
        return {cat: category_stats[cat] for cat in sorted_categories}

    def _calculate_monthly_category_stats(self, documents: List[Dict]) -> Dict[str, Dict[str, Dict]]:
        monthly_category_stats = defaultdict(lambda: defaultdict(lambda: {'count': 0, 'words': 0}))
        
        for doc in documents:
            month = doc.get('month', '未知')
            category = doc.get('category', '未分类')
            monthly_category_stats[month][category]['count'] += 1
            monthly_category_stats[month][category]['words'] += doc.get('word_count', 0)
        
        sorted_result = {}
        for month in sorted(monthly_category_stats.keys(), reverse=True):
            sorted_categories = sorted(
                monthly_category_stats[month].keys(),
                key=lambda x: monthly_category_stats[month][x]['count'],
                reverse=True
            )
            sorted_result[month] = {
                cat: monthly_category_stats[month][cat] for cat in sorted_categories
            }
        
        return sorted_result

    def _generate_statistics_text(
        self, 
        documents: List[Dict], 
        monthly_stats: Dict[str, Dict], 
        category_stats: Dict[str, Dict],
        monthly_category_stats: Dict[str, Dict[str, Dict]]
    ) -> str:
        total_docs = len(documents)
        total_words = sum(doc.get('word_count', 0) for doc in documents)
        avg_words = total_words / total_docs if total_docs > 0 else 0
        
        text = "=" * 80 + "\n"
        text += "                             稿件产出统计报告\n"
        text += "=" * 80 + "\n"
        text += f"统计日期: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        text += f"统计范围: {total_docs} 篇稿件\n"
        text += "-" * 80 + "\n\n"
        
        text += "【一、总体统计】\n"
        text += "-" * 40 + "\n"
        text += f"  总稿件数: {total_docs} 篇\n"
        text += f"  总字数: {total_words:,} 字\n"
        text += f"  平均每篇字数: {avg_words:.0f} 字\n\n"
        
        text += "【二、按月份统计】\n"
        text += "-" * 40 + "\n"
        text += "  月份          稿件数    字数          占比\n"
        text += "  " + "-" * 48 + "\n"
        
        for month, stats in monthly_stats.items():
            count = stats['count']
            words = stats['words']
            count_ratio = (count / total_docs * 100) if total_docs > 0 else 0
            text += f"  {month:<12} {count:<8} {words:<12,} {count_ratio:.1f}%\n"
        
        text += "\n"
        
        text += "【三、按分类统计】\n"
        text += "-" * 40 + "\n"
        text += "  分类          稿件数    字数          占比\n"
        text += "  " + "-" * 48 + "\n"
        
        for category, stats in category_stats.items():
            count = stats['count']
            words = stats['words']
            count_ratio = (count / total_docs * 100) if total_docs > 0 else 0
            text += f"  {category:<12} {count:<8} {words:<12,} {count_ratio:.1f}%\n"
        
        text += "\n"
        
        text += "【四、按月份-分类交叉统计】\n"
        text += "-" * 40 + "\n"
        
        for month, categories in monthly_category_stats.items():
            text += f"\n  {month}:\n"
            text += "    " + "-" * 45 + "\n"
            text += "    分类          稿件数    字数\n"
            text += "    " + "-" * 45 + "\n"
            
            for category, stats in categories.items():
                text += f"    {category:<12} {stats['count']:<8} {stats['words']:<12,}\n"
        
        text += "\n" + "=" * 80 + "\n"
        text += "                             报告结束\n"
        text += "=" * 80 + "\n"
        
        return text

    def generate_excel_statistics(self, documents: List[Dict], output_path: str = None) -> str:
        if not documents:
            raise ValueError("没有文档可生成统计")
        
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
            from openpyxl.chart import BarChart, Reference, PieChart
            import pandas as pd
        except ImportError:
            raise ImportError("请安装 openpyxl 和 pandas 以支持Excel格式输出")
        
        if output_path is None:
            base_name = os.path.splitext(self.output_config['stats_file'])[0]
            output_path = os.path.join(os.getcwd(), f"{base_name}.xlsx")
        
        monthly_stats = self._calculate_monthly_stats(documents)
        category_stats = self._calculate_category_stats(documents)
        monthly_category_stats = self._calculate_monthly_category_stats(documents)
        
        wb = Workbook()
        
        ws_overview = wb.active
        ws_overview.title = "总体统计"
        
        header_font = Font(bold=True, size=12, color="FFFFFF")
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center")
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        ws_overview['A1'] = "稿件产出统计报告"
        ws_overview['A1'].font = Font(bold=True, size=16)
        ws_overview.merge_cells('A1:D1')
        ws_overview['A2'] = f"统计日期: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        ws_overview.merge_cells('A2:D2')
        ws_overview['A3'] = f"总稿件数: {len(documents)} 篇"
        ws_overview.merge_cells('A3:D3')
        ws_overview['A4'] = f"总字数: {sum(doc.get('word_count', 0) for doc in documents):,} 字"
        ws_overview.merge_cells('A4:D4')
        
        ws_monthly = wb.create_sheet("按月份统计")
        monthly_data = []
        for month, stats in monthly_stats.items():
            monthly_data.append({
                '月份': month,
                '稿件数': stats['count'],
                '字数': stats['words']
            })
        monthly_df = pd.DataFrame(monthly_data)
        
        for col_idx, col_name in enumerate(monthly_df.columns, 1):
            cell = ws_monthly.cell(row=1, column=col_idx, value=col_name)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = thin_border
        
        for row_idx, row_data in enumerate(monthly_df.values, 2):
            for col_idx, value in enumerate(row_data, 1):
                cell = ws_monthly.cell(row=row_idx, column=col_idx, value=value)
                cell.border = thin_border
        
        ws_category = wb.create_sheet("按分类统计")
        category_data = []
        for category, stats in category_stats.items():
            category_data.append({
                '分类': category,
                '稿件数': stats['count'],
                '字数': stats['words']
            })
        category_df = pd.DataFrame(category_data)
        
        for col_idx, col_name in enumerate(category_df.columns, 1):
            cell = ws_category.cell(row=1, column=col_idx, value=col_name)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = thin_border
        
        for row_idx, row_data in enumerate(category_df.values, 2):
            for col_idx, value in enumerate(row_data, 1):
                cell = ws_category.cell(row=row_idx, column=col_idx, value=value)
                cell.border = thin_border
        
        for ws in [ws_monthly, ws_category]:
            for column in ws.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = max_length + 2
                ws.column_dimensions[column_letter].width = adjusted_width
        
        wb.save(output_path)
        
        return output_path

    def _ensure_output_directory(self, file_path: str):
        directory = os.path.dirname(file_path)
        if directory and not os.path.exists(directory):
            os.makedirs(directory, exist_ok=True)

    def get_statistics_summary(self, documents: List[Dict]) -> Dict:
        if not documents:
            return {
                'total_documents': 0,
                'total_words': 0,
                'avg_words_per_doc': 0,
                'monthly_stats': {},
                'category_stats': {},
                'monthly_category_stats': {}
            }
        
        total_docs = len(documents)
        total_words = sum(doc.get('word_count', 0) for doc in documents)
        avg_words = total_words / total_docs if total_docs > 0 else 0
        
        return {
            'total_documents': total_docs,
            'total_words': total_words,
            'avg_words_per_doc': avg_words,
            'monthly_stats': self._calculate_monthly_stats(documents),
            'category_stats': self._calculate_category_stats(documents),
            'monthly_category_stats': self._calculate_monthly_category_stats(documents)
        }
