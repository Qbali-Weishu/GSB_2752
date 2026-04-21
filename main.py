import os
import sys
from typing import List, Optional

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.scanner import DocumentScanner
from src.classifier import KeywordClassifier
from src.indexer import IndexGenerator
from src.statistics import StatisticsReporter
from src.generator import DocumentGenerator
from src.config import DEFAULT_KEYWORD_RULES


console = Console()


@click.group()
@click.version_option(version='1.0.0', prog_name='稿件索引工具')
def cli():
    """
    稿件索引管理工具 - 帮助您管理和统计散落的文案稿件
    
    主要功能：
    - 递归扫描文档文件
    - 自动提取元数据（标题、字数、创建日期）
    - 基于关键词自动分类打标签
    - 生成稿件索引表
    - 输出按月份和分类的统计报表
    - 生成模拟文档用于测试
    """
    pass


@cli.command()
@click.argument('work_dir', type=click.Path(exists=True, file_okay=False, dir_okay=True))
@click.option('--output', '-o', default=None, help='输出目录路径')
@click.option('--format', '-f', 'output_format', default='csv', 
              type=click.Choice(['csv', 'excel', 'both']),
              help='输出格式：csv、excel或both')
@click.option('--extensions', '-e', default=None, 
              help='指定扫描的文件扩展名，多个用逗号分隔（如：.txt,.md,.docx）')
@click.option('--verbose', '-v', is_flag=True, help='显示详细信息')
def scan(work_dir, output, output_format, extensions, verbose):
    """
    扫描指定工作目录并生成稿件索引和统计报表
    
    WORK_DIR: 要扫描的工作目录路径
    
    示例：
      稿件索引工具 scan ./projects
      稿件索引工具 scan ./documents -o ./output -f excel
      稿件索引工具 scan ./data -e .txt,.md
    """
    try:
        work_dir = os.path.abspath(work_dir)
        
        if output is None:
            output = work_dir
        else:
            output = os.path.abspath(output)
            if not os.path.exists(output):
                os.makedirs(output, exist_ok=True)
        
        console.print(Panel.fit(
            f"[bold blue]开始扫描工作目录[/bold blue]\n"
            f"工作目录: {work_dir}\n"
            f"输出目录: {output}",
            title="稿件索引工具"
        ))
        
        if extensions:
            ext_list = [e.strip() if e.strip().startswith('.') else f'.{e.strip()}' 
                        for e in extensions.split(',')]
            if verbose:
                console.print(f"指定扫描的扩展名: {', '.join(ext_list)}")
            scanner = DocumentScanner(work_dir, ext_list)
        else:
            if verbose:
                console.print("使用默认支持的扩展名: .txt, .md, .doc, .docx, .pdf")
            scanner = DocumentScanner(work_dir)
        
        with console.status("[bold green]正在扫描文档...[/bold green]"):
            documents = scanner.scan()
        
        if not documents:
            console.print("[yellow]警告: 未找到任何支持的文档文件[/yellow]")
            return
        
        console.print(f"[green]✓ 成功扫描到 {len(documents)} 个文档[/green]")
        
        with console.status("[bold green]正在分类文档...[/bold green]"):
            classifier = KeywordClassifier()
            classified_docs = classifier.classify_documents(documents)
        
        console.print("[green]✓ 文档分类完成[/green]")
        
        with console.status("[bold green]正在生成索引表...[/bold green]"):
            indexer = IndexGenerator()
            
            index_files = []
            
            if output_format in ['csv', 'both']:
                csv_path = os.path.join(output, '稿件索引表.csv')
                indexer.generate_index(classified_docs, csv_path)
                index_files.append(csv_path)
                console.print(f"[green]✓ CSV索引表已生成: {csv_path}[/green]")
            
            if output_format in ['excel', 'both']:
                try:
                    excel_path = os.path.join(output, '稿件索引表.xlsx')
                    indexer.generate_excel_index(classified_docs, excel_path)
                    index_files.append(excel_path)
                    console.print(f"[green]✓ Excel索引表已生成: {excel_path}[/green]")
                except ImportError:
                    console.print("[yellow]警告: 未安装openpyxl或pandas，无法生成Excel格式[/yellow]")
                    console.print("[yellow]提示: 运行 pip install openpyxl pandas 安装依赖[/yellow]")
        
        with console.status("[bold green]正在生成统计报表...[/bold green]"):
            reporter = StatisticsReporter()
            
            stats_path = os.path.join(output, '产出统计报告.txt')
            reporter.generate_statistics(classified_docs, stats_path)
            console.print(f"[green]✓ 统计报表已生成: {stats_path}[/green]")
        
        summary = indexer.get_index_summary(classified_docs)
        
        console.print("\n" + "=" * 60)
        console.print("[bold blue]扫描结果摘要[/bold blue]")
        console.print("=" * 60)
        console.print(f"总稿件数: {summary['total_documents']} 篇")
        console.print(f"总字数: {summary['total_words']:,} 字")
        console.print(f"平均每篇字数: {summary['total_words'] / summary['total_documents']:.0f} 字")
        
        console.print("\n[bold]按分类统计:[/bold]")
        category_table = Table(show_header=True, header_style="bold magenta")
        category_table.add_column("分类", style="dim")
        category_table.add_column("稿件数", justify="right")
        category_table.add_column("字数", justify="right")
        category_table.add_column("占比", justify="right")
        
        for category, stats in summary['categories'].items():
            count = stats['count']
            words = stats['words']
            ratio = (count / summary['total_documents'] * 100) if summary['total_documents'] > 0 else 0
            category_table.add_row(
                category,
                f"{count} 篇",
                f"{words:,} 字",
                f"{ratio:.1f}%"
            )
        
        console.print(category_table)
        
        console.print("\n[bold]按月份统计:[/bold]")
        month_table = Table(show_header=True, header_style="bold cyan")
        month_table.add_column("月份", style="dim")
        month_table.add_column("稿件数", justify="right")
        month_table.add_column("字数", justify="right")
        month_table.add_column("占比", justify="right")
        
        for month in sorted(summary['months'].keys(), reverse=True):
            stats = summary['months'][month]
            count = stats['count']
            words = stats['words']
            ratio = (count / summary['total_documents'] * 100) if summary['total_documents'] > 0 else 0
            month_table.add_row(
                month,
                f"{count} 篇",
                f"{words:,} 字",
                f"{ratio:.1f}%"
            )
        
        console.print(month_table)
        
        console.print("\n[green]扫描完成！所有输出文件已保存到:[/green]")
        console.print(f"  {output}")
        
    except Exception as e:
        console.print(f"[bold red]错误: {str(e)}[/bold red]")
        if verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


@cli.command()
@click.argument('output_dir', type=click.Path(file_okay=False, dir_okay=True))
@click.option('--count', '-n', default=10, help='生成的文档数量（默认10）')
@click.option('--categories', '-c', default=None, 
              help='指定生成的文档分类，多个用逗号分隔（如：技术文档,产品策划）')
@click.option('--min-words', default=300, help='每篇文档的最少字数（默认300）')
@click.option('--max-words', default=2000, help='每篇文档的最多字数（默认2000）')
@click.option('--verbose', '-v', is_flag=True, help='显示详细信息')
@click.option('--verify', '-y', is_flag=True, help='生成后自动验证准确性')
def generate(output_dir, count, categories, min_words, max_words, verbose, verify):
    """
    生成模拟稿件文档用于测试
    
    OUTPUT_DIR: 生成文档的输出目录
    
    示例：
      稿件索引工具 generate ./test_docs
      稿件索引工具 generate ./samples -n 20
      稿件索引工具 generate ./demo -c 技术文档,营销文案 -n 15 --verify
    """
    try:
        output_dir = os.path.abspath(output_dir)
        
        if not os.path.exists(output_dir):
            os.makedirs(output_dir, exist_ok=True)
        
        console.print(Panel.fit(
            f"[bold blue]开始生成模拟文档[/bold blue]\n"
            f"输出目录: {output_dir}\n"
            f"文档数量: {count}\n"
            f"字数范围: {min_words} - {max_words}",
            title="稿件索引工具 - 模拟文档生成"
        ))
        
        if categories:
            category_list = [c.strip() for c in categories.split(',')]
            if verbose:
                console.print(f"指定生成的分类: {', '.join(category_list)}")
        else:
            category_list = list(DEFAULT_KEYWORD_RULES.keys())
            if verbose:
                console.print(f"使用默认分类: {', '.join(category_list)}")
        
        config = {
            'min_word_count': min_words,
            'max_word_count': max_words,
            'default_categories': category_list,
        }
        
        with console.status("[bold green]正在生成模拟文档...[/bold green]"):
            generator = DocumentGenerator(config)
            generated_docs = generator.generate_documents(
                output_dir, 
                count=count,
                categories=category_list
            )
        
        console.print(f"[green]✓ 成功生成 {len(generated_docs)} 个模拟文档[/green]")
        
        if verbose:
            console.print("\n[bold]生成的文档列表:[/bold]")
            for doc in generated_docs:
                console.print(
                    f"  - {doc['filename']} | "
                    f"分类: {doc['expected_category']} | "
                    f"字数: {doc['word_count']:,} | "
                    f"日期: {doc['create_date'].strftime('%Y-%m-%d')}"
                )
        
        if verify:
            console.print("\n[bold blue]开始验证生成的文档...[/bold blue]")
            
            with console.status("[bold green]正在扫描生成的文档...[/bold green]"):
                scanner = DocumentScanner(output_dir)
                scanned_docs = scanner.scan()
            
            console.print(f"[green]✓ 扫描到 {len(scanned_docs)} 个文档[/green]")
            
            with console.status("[bold green]正在分类文档...[/bold green]"):
                classifier = KeywordClassifier()
                classified_docs = classifier.classify_documents(scanned_docs)
            
            with console.status("[bold green]正在验证结果...[/bold green]"):
                verification = generator.verify_generation(classified_docs)
            
            console.print("\n" + "=" * 60)
            console.print("[bold blue]验证结果[/bold blue]")
            console.print("=" * 60)
            console.print(f"生成文档数: {verification['total_generated']}")
            console.print(f"扫描文档数: {verification['total_scanned']}")
            console.print(f"平均字数统计准确率: {verification['avg_word_accuracy']:.1f}%")
            console.print(f"分类准确率: {verification['category_accuracy_rate']:.1f}%")
            
            if verification['issues']:
                console.print(f"\n[yellow]发现 {len(verification['issues'])} 个问题:[/yellow]")
                for issue in verification['issues']:
                    if issue['type'] == 'word_count_mismatch':
                        console.print(
                            f"  [yellow]- 字数不匹配: {os.path.basename(issue['file'])}[/yellow]\n"
                            f"    预期: {issue['expected']}, 实际: {issue['actual']}, "
                            f"准确率: {issue['accuracy']:.1f}%"
                        )
                    elif issue['type'] == 'category_mismatch':
                        console.print(
                            f"  [yellow]- 分类不匹配: {os.path.basename(issue['file'])}[/yellow]\n"
                            f"    预期: {issue['expected']}, 实际: {issue['actual']}"
                        )
            else:
                console.print("\n[green]✓ 所有验证通过！[/green]")
            
            indexer = IndexGenerator()
            csv_path = os.path.join(output_dir, '验证索引表.csv')
            indexer.generate_index(classified_docs, csv_path)
            console.print(f"\n[green]✓ 验证索引表已生成: {csv_path}[/green]")
            
            reporter = StatisticsReporter()
            stats_path = os.path.join(output_dir, '验证统计报告.txt')
            reporter.generate_statistics(classified_docs, stats_path)
            console.print(f"[green]✓ 验证统计报告已生成: {stats_path}[/green]")
        
        console.print(f"\n[green]模拟文档生成完成！所有文件已保存到:[/green]")
        console.print(f"  {output_dir}")
        
    except Exception as e:
        console.print(f"[bold red]错误: {str(e)}[/bold red]")
        if verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


@cli.command()
@click.argument('work_dir', type=click.Path(exists=True, file_okay=False, dir_okay=True))
@click.option('--output', '-o', default=None, help='输出目录路径')
@click.option('--format', '-f', 'output_format', default='csv', 
              type=click.Choice(['csv', 'excel', 'both']),
              help='输出格式')
@click.option('--keyword', '-k', multiple=True, 
              help='搜索关键词（可多次使用）')
@click.option('--category', '-c', help='按分类筛选')
@click.option('--month', '-m', help='按月份筛选（格式：YYYY-MM）')
@click.option('--verbose', '-v', is_flag=True, help='显示详细信息')
def search(work_dir, output, output_format, keyword, category, month, verbose):
    """
    搜索和筛选文档
    
    WORK_DIR: 要搜索的工作目录
    
    示例：
      稿件索引工具 search ./projects -k 人工智能
      稿件索引工具 search ./documents -c 技术文档 -m 2024-01
      稿件索引工具 search ./data -k 产品 -k 营销
    """
    try:
        work_dir = os.path.abspath(work_dir)
        
        if output is None:
            output = work_dir
        else:
            output = os.path.abspath(output)
            if not os.path.exists(output):
                os.makedirs(output, exist_ok=True)
        
        console.print(Panel.fit(
            f"[bold blue]开始搜索文档[/bold blue]\n"
            f"工作目录: {work_dir}\n"
            f"关键词: {', '.join(keyword) if keyword else '无'}\n"
            f"分类筛选: {category if category else '无'}\n"
            f"月份筛选: {month if month else '无'}",
            title="稿件索引工具 - 文档搜索"
        ))
        
        with console.status("[bold green]正在扫描文档...[/bold green]"):
            scanner = DocumentScanner(work_dir)
            documents = scanner.scan()
        
        if not documents:
            console.print("[yellow]警告: 未找到任何支持的文档文件[/yellow]")
            return
        
        with console.status("[bold green]正在分类文档...[/bold green]"):
            classifier = KeywordClassifier()
            classified_docs = classifier.classify_documents(documents)
        
        filtered_docs = classified_docs
        
        if keyword:
            filtered_docs = [
                doc for doc in filtered_docs
                if any(kw.lower() in doc.get('title', '').lower() or 
                       any(kw.lower() in tag.lower() for tag in doc.get('tags', []))
                       for kw in keyword)
            ]
        
        if category:
            filtered_docs = [
                doc for doc in filtered_docs
                if doc.get('category', '') == category
            ]
        
        if month:
            filtered_docs = [
                doc for doc in filtered_docs
                if doc.get('month', '') == month
            ]
        
        if not filtered_docs:
            console.print("[yellow]警告: 没有找到符合条件的文档[/yellow]")
            return
        
        console.print(f"[green]✓ 找到 {len(filtered_docs)} 个符合条件的文档[/green]")
        
        console.print("\n[bold]搜索结果:[/bold]")
        result_table = Table(show_header=True, header_style="bold green")
        result_table.add_column("#", style="dim", width=4)
        result_table.add_column("标题", style="dim")
        result_table.add_column("分类", style="dim")
        result_table.add_column("字数", justify="right")
        result_table.add_column("月份", style="dim")
        
        for idx, doc in enumerate(filtered_docs, 1):
            result_table.add_row(
                str(idx),
                doc.get('title', '')[:30],
                doc.get('category', ''),
                f"{doc.get('word_count', 0):,}",
                doc.get('month', '')
            )
        
        console.print(result_table)
        
        with console.status("[bold green]正在生成搜索结果索引...[/bold green]"):
            indexer = IndexGenerator()
            
            if output_format in ['csv', 'both']:
                csv_path = os.path.join(output, '搜索结果索引表.csv')
                indexer.generate_index(filtered_docs, csv_path)
                console.print(f"[green]✓ CSV搜索结果已生成: {csv_path}[/green]")
            
            if output_format in ['excel', 'both']:
                try:
                    excel_path = os.path.join(output, '搜索结果索引表.xlsx')
                    indexer.generate_excel_index(filtered_docs, excel_path)
                    console.print(f"[green]✓ Excel搜索结果已生成: {excel_path}[/green]")
                except ImportError:
                    console.print("[yellow]警告: 未安装openpyxl或pandas，无法生成Excel格式[/yellow]")
        
        console.print("\n[green]搜索完成！[/green]")
        
    except Exception as e:
        console.print(f"[bold red]错误: {str(e)}[/bold red]")
        if verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


@cli.command()
@click.option('--work-dir', '-d', default=None, 
              help='工作目录（默认使用当前目录生成模拟数据）')
@click.option('--output', '-o', default=None, help='输出目录路径')
@click.option('--count', '-n', default=20, help='生成的模拟文档数量（默认20）')
@click.option('--verbose', '-v', is_flag=True, help='显示详细信息')
def demo(work_dir, output, count, verbose):
    """
    运行完整演示流程
    
    该命令会：
    1. 生成模拟文档（如果未指定工作目录）
    2. 扫描所有文档
    3. 自动分类打标签
    4. 生成索引表和统计报表
    5. 验证结果准确性
    
    示例：
      稿件索引工具 demo
      稿件索引工具 demo -d ./my_docs -n 30
    """
    try:
        if work_dir is None:
            work_dir = os.path.join(os.getcwd(), 'demo_docs')
            console.print(Panel.fit(
                f"[bold blue]运行完整演示流程[/bold blue]\n"
                f"生成模拟文档目录: {work_dir}\n"
                f"文档数量: {count}",
                title="稿件索引工具 - 完整演示"
            ))
            
            if not os.path.exists(work_dir):
                os.makedirs(work_dir, exist_ok=True)
            
            console.print("\n[bold]第一步: 生成模拟文档[/bold]")
            with console.status("[bold green]正在生成模拟文档...[/bold green]"):
                generator = DocumentGenerator()
                generated_docs = generator.generate_documents(work_dir, count=count)
            
            console.print(f"[green]✓ 成功生成 {len(generated_docs)} 个模拟文档[/green]")
        else:
            work_dir = os.path.abspath(work_dir)
            if not os.path.exists(work_dir):
                console.print(f"[bold red]错误: 工作目录不存在: {work_dir}[/bold red]")
                sys.exit(1)
            
            console.print(Panel.fit(
                f"[bold blue]运行完整演示流程[/bold blue]\n"
                f"工作目录: {work_dir}",
                title="稿件索引工具 - 完整演示"
            ))
            generator = None
        
        if output is None:
            output = work_dir
        else:
            output = os.path.abspath(output)
            if not os.path.exists(output):
                os.makedirs(output, exist_ok=True)
        
        console.print("\n[bold]第二步: 扫描文档[/bold]")
        with console.status("[bold green]正在扫描文档...[/bold green]"):
            scanner = DocumentScanner(work_dir)
            documents = scanner.scan()
        
        if not documents:
            console.print("[yellow]警告: 未找到任何支持的文档文件[/yellow]")
            return
        
        console.print(f"[green]✓ 扫描到 {len(documents)} 个文档[/green]")
        
        console.print("\n[bold]第三步: 分类文档[/bold]")
        with console.status("[bold green]正在分类文档...[/bold green]"):
            classifier = KeywordClassifier()
            classified_docs = classifier.classify_documents(documents)
        
        console.print("[green]✓ 文档分类完成[/green]")
        
        console.print("\n[bold]第四步: 生成索引表[/bold]")
        with console.status("[bold green]正在生成索引表...[/bold green]"):
            indexer = IndexGenerator()
            
            csv_path = os.path.join(output, '稿件索引表.csv')
            indexer.generate_index(classified_docs, csv_path)
            console.print(f"[green]✓ CSV索引表已生成: {csv_path}[/green]")
            
            try:
                excel_path = os.path.join(output, '稿件索引表.xlsx')
                indexer.generate_excel_index(classified_docs, excel_path)
                console.print(f"[green]✓ Excel索引表已生成: {excel_path}[/green]")
            except ImportError:
                console.print("[yellow]警告: 未安装openpyxl或pandas，无法生成Excel格式[/yellow]")
        
        console.print("\n[bold]第五步: 生成统计报表[/bold]")
        with console.status("[bold green]正在生成统计报表...[/bold green]"):
            reporter = StatisticsReporter()
            stats_path = os.path.join(output, '产出统计报告.txt')
            reporter.generate_statistics(classified_docs, stats_path)
            console.print(f"[green]✓ 统计报表已生成: {stats_path}[/green]")
        
        if generator:
            console.print("\n[bold]第六步: 验证结果[/bold]")
            with console.status("[bold green]正在验证结果...[/bold green]"):
                verification = generator.verify_generation(classified_docs)
            
            console.print(f"平均字数统计准确率: {verification['avg_word_accuracy']:.1f}%")
            console.print(f"分类准确率: {verification['category_accuracy_rate']:.1f}%")
            
            if verification['issues']:
                console.print(f"[yellow]发现 {len(verification['issues'])} 个问题[/yellow]")
            else:
                console.print("[green]✓ 所有验证通过！[/green]")
        
        summary = indexer.get_index_summary(classified_docs)
        
        console.print("\n" + "=" * 60)
        console.print("[bold blue]演示结果摘要[/bold blue]")
        console.print("=" * 60)
        console.print(f"总稿件数: {summary['total_documents']} 篇")
        console.print(f"总字数: {summary['total_words']:,} 字")
        console.print(f"平均每篇字数: {summary['total_words'] / summary['total_documents']:.0f} 字")
        
        console.print("\n[bold]按分类统计:[/bold]")
        for category, stats in summary['categories'].items():
            console.print(
                f"  {category}: {stats['count']} 篇, {stats['words']:,} 字"
            )
        
        console.print(f"\n[green]演示完成！所有输出文件已保存到:[/green]")
        console.print(f"  {output}")
        
    except Exception as e:
        console.print(f"[bold red]错误: {str(e)}[/bold red]")
        if verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    cli()
