import os
import sys
import logging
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
from src.config_manager import get_config, get_logger, ConfigurationManager
from src.cache_manager import get_cache_manager, CacheManager

console = Console()
logger = get_logger('doc_indexer.cli')


@click.group()
@click.option('--config', '-c', 'config_path', default=None, 
              type=click.Path(exists=False, dir_okay=False),
              help='配置文件路径（支持YAML/JSON格式）')
@click.option('--verbose', '-v', is_flag=True, help='显示详细日志信息')
@click.option('--quiet', '-q', is_flag=True, help='静默模式，只显示错误信息')
@click.version_option(version='2.0.0', prog_name='稿件索引工具')
@click.pass_context
def cli(ctx, config_path, verbose, quiet):
    """
    稿件索引管理工具 v2.0 - 帮助您管理和统计散落的文案稿件
    
    主要功能：
    - 递归扫描文档文件（支持增量扫描缓存）
    - 自动提取元数据（标题、字数、创建日期、修改日期）
    - 基于关键词自动分类打标签（支持朴素贝叶斯算法）
    - 生成稿件索引表（CSV/Excel格式）
    - 输出按月份和分类的统计报表
    - 生成模拟文档用于测试
    - 支持自定义配置文件（YAML/JSON格式）
    
    新增功能：
    - --config: 指定自定义配置文件
    - --cache: 启用增量扫描缓存
    - 详细的日志记录系统
    - 区分创建时间和修改时间
    """
    ctx.ensure_object(dict)
    ctx.obj['config_path'] = config_path
    
    if verbose:
        logging.getLogger('doc_indexer').setLevel(logging.DEBUG)
    elif quiet:
        logging.getLogger('doc_indexer').setLevel(logging.ERROR)
    else:
        logging.getLogger('doc_indexer').setLevel(logging.INFO)
    
    if config_path:
        logger.info(f"使用配置文件: {config_path}")


@cli.command()
@click.argument('work_dir', type=click.Path(exists=True, file_okay=False, dir_okay=True))
@click.option('--output', '-o', default=None, help='输出目录路径')
@click.option('--format', '-f', 'output_format', default='csv', 
              type=click.Choice(['csv', 'excel', 'both']),
              help='输出格式：csv、excel或both')
@click.option('--extensions', '-e', default=None, 
              help='指定扫描的文件扩展名，多个用逗号分隔（如：.txt,.md,.docx）')
@click.option('--cache', '--enable-cache', 'use_cache', is_flag=True, 
              help='启用增量扫描缓存（大项目可显著提升速度）')
@click.option('--cache-dir', default=None, 
              help='缓存目录路径（默认：./.doc_indexer_cache）')
@click.option('--clear-cache', 'clear_cache_flag', is_flag=True, 
              help='扫描前先清空缓存')
@click.pass_context
def scan(ctx, work_dir, output, output_format, extensions, use_cache, cache_dir, clear_cache_flag):
    """
    扫描指定工作目录并生成稿件索引和统计报表
    
    WORK_DIR: 要扫描的工作目录路径
    
    示例：
      稿件索引工具 scan ./projects
      稿件索引工具 scan ./documents -o ./output -f excel
      稿件索引工具 scan ./data -e .txt,.md
      稿件索引工具 scan ./large_project --cache  # 启用缓存
      稿件索引工具 scan ./large_project --cache --clear-cache  # 先清缓存再扫描
    """
    try:
        work_dir = os.path.abspath(work_dir)
        config_path = ctx.obj.get('config_path')
        
        if output is None:
            output = work_dir
        else:
            output = os.path.abspath(output)
            if not os.path.exists(output):
                os.makedirs(output, exist_ok=True)
        
        cache_manager = None
        if use_cache:
            if cache_dir:
                cache_manager = CacheManager(cache_dir=cache_dir)
            else:
                cache_manager = get_cache_manager()
            
            if clear_cache_flag:
                cache_manager.clear_cache()
                console.print("[green]✓ 缓存已清空[/green]")
            
            cache_stats = cache_manager.get_cache_stats()
            console.print(f"[blue]使用缓存: {cache_stats['cache_file']}[/blue]")
            console.print(f"[blue]当前缓存条目: {cache_stats['total_cached_files']} 个[/blue]")
        
        console.print(Panel.fit(
            f"[bold blue]开始扫描工作目录[/bold blue]\n"
            f"工作目录: {work_dir}\n"
            f"输出目录: {output}\n"
            f"使用缓存: {'是' if use_cache else '否'}\n"
            f"配置文件: {config_path if config_path else '默认'}",
            title="稿件索引工具 v2.0"
        ))
        
        if extensions:
            ext_list = [e.strip() if e.strip().startswith('.') else f'.{e.strip()}' 
                        for e in extensions.split(',')]
            logger.info(f"指定扫描的扩展名: {', '.join(ext_list)}")
            scanner = DocumentScanner(
                work_dir, 
                ext_list, 
                config_path=config_path,
                use_cache=use_cache,
                cache_manager=cache_manager
            )
        else:
            logger.info("使用默认支持的扩展名: .txt, .md, .doc, .docx, .pdf")
            scanner = DocumentScanner(
                work_dir, 
                config_path=config_path,
                use_cache=use_cache,
                cache_manager=cache_manager
            )
        
        with console.status("[bold green]正在扫描文档...[/bold green]"):
            documents = scanner.scan()
        
        scan_stats = scanner.get_scan_stats()
        console.print(f"[green]✓ 成功扫描到 {len(documents)} 个文档[/green]")
        if use_cache:
            console.print(f"  统计: 总数={scan_stats['total_files']}, "
                         f"缓存命中={scan_stats['cached_files']}, "
                         f"新增/修改={scan_stats['new_files']}, "
                         f"错误={scan_stats['error_files']}")
        
        if not documents:
            console.print("[yellow]警告: 未找到任何支持的文档文件[/yellow]")
            return
        
        with console.status("[bold green]正在分类文档...[/bold green]"):
            classifier = KeywordClassifier(config_path=config_path)
            classified_docs = classifier.classify_documents(documents)
        
        console.print("[green]✓ 文档分类完成[/green]")
        
        with console.status("[bold green]正在生成索引表...[/bold green]"):
            indexer = IndexGenerator(config_path=config_path)
            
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
            reporter = StatisticsReporter(config_path=config_path)
            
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
        logger.error(f"扫描失败: {str(e)}", exc_info=True)
        console.print(f"[bold red]错误: {str(e)}[/bold red]")
        sys.exit(1)


@cli.command()
@click.argument('output_dir', type=click.Path(file_okay=False, dir_okay=True))
@click.option('--count', '-n', default=10, help='生成的文档数量（默认10）')
@click.option('--categories', '-c', default=None, 
              help='指定生成的文档分类，多个用逗号分隔（如：技术文档,产品策划）')
@click.option('--min-words', default=300, help='每篇文档的最少字数（默认300）')
@click.option('--max-words', default=2000, help='每篇文档的最多字数（默认2000）')
@click.option('--verify', '-y', is_flag=True, help='生成后自动验证准确性')
@click.pass_context
def generate(ctx, output_dir, count, categories, min_words, max_words, verify):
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
        config_path = ctx.obj.get('config_path')
        
        if not os.path.exists(output_dir):
            os.makedirs(output_dir, exist_ok=True)
        
        config = get_config(config_path)
        if categories:
            category_list = [c.strip() for c in categories.split(',')]
            logger.info(f"指定生成的分类: {', '.join(category_list)}")
        else:
            category_list = list(config.get_categories().keys())
            logger.info(f"使用默认分类: {', '.join(category_list)}")
        
        console.print(Panel.fit(
            f"[bold blue]开始生成模拟文档[/bold blue]\n"
            f"输出目录: {output_dir}\n"
            f"文档数量: {count}\n"
            f"字数范围: {min_words} - {max_words}",
            title="稿件索引工具 - 模拟文档生成"
        ))
        
        generator_config = {
            'min_word_count': min_words,
            'max_word_count': max_words,
            'default_categories': category_list,
        }
        
        with console.status("[bold green]正在生成模拟文档...[/bold green]"):
            generator = DocumentGenerator(generator_config)
            generated_docs = generator.generate_documents(
                output_dir, 
                count=count,
                categories=category_list
            )
        
        console.print(f"[green]✓ 成功生成 {len(generated_docs)} 个模拟文档[/green]")
        
        if verify:
            console.print("\n[bold blue]开始验证生成的文档...[/bold blue]")
            
            with console.status("[bold green]正在扫描生成的文档...[/bold green]"):
                scanner = DocumentScanner(output_dir, config_path=config_path)
                scanned_docs = scanner.scan()
            
            console.print(f"[green]✓ 扫描到 {len(scanned_docs)} 个文档[/green]")
            
            with console.status("[bold green]正在分类文档...[/bold green]"):
                classifier = KeywordClassifier(config_path=config_path)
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
                for issue in verification['issues'][:10]:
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
            
            indexer = IndexGenerator(config_path=config_path)
            csv_path = os.path.join(output_dir, '验证索引表.csv')
            indexer.generate_index(classified_docs, csv_path)
            console.print(f"\n[green]✓ 验证索引表已生成: {csv_path}[/green]")
            
            reporter = StatisticsReporter(config_path=config_path)
            stats_path = os.path.join(output_dir, '验证统计报告.txt')
            reporter.generate_statistics(classified_docs, stats_path)
            console.print(f"[green]✓ 验证统计报告已生成: {stats_path}[/green]")
        
        console.print(f"\n[green]模拟文档生成完成！所有文件已保存到:[/green]")
        console.print(f"  {output_dir}")
        
    except Exception as e:
        logger.error(f"生成模拟文档失败: {str(e)}", exc_info=True)
        console.print(f"[bold red]错误: {str(e)}[/bold red]")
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
@click.option('--cache', '--enable-cache', 'use_cache', is_flag=True, 
              help='启用增量扫描缓存')
@click.pass_context
def search(ctx, work_dir, output, output_format, keyword, category, month, use_cache):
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
        config_path = ctx.obj.get('config_path')
        
        if output is None:
            output = work_dir
        else:
            output = os.path.abspath(output)
            if not os.path.exists(output):
                os.makedirs(output, exist_ok=True)
        
        cache_manager = None
        if use_cache:
            cache_manager = get_cache_manager()
        
        console.print(Panel.fit(
            f"[bold blue]开始搜索文档[/bold blue]\n"
            f"工作目录: {work_dir}\n"
            f"关键词: {', '.join(keyword) if keyword else '无'}\n"
            f"分类筛选: {category if category else '无'}\n"
            f"月份筛选: {month if month else '无'}",
            title="稿件索引工具 - 文档搜索"
        ))
        
        with console.status("[bold green]正在扫描文档...[/bold green]"):
            scanner = DocumentScanner(
                work_dir, 
                config_path=config_path,
                use_cache=use_cache,
                cache_manager=cache_manager
            )
            documents = scanner.scan()
        
        if not documents:
            console.print("[yellow]警告: 未找到任何支持的文档文件[/yellow]")
            return
        
        with console.status("[bold green]正在分类文档...[/bold green]"):
            classifier = KeywordClassifier(config_path=config_path)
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
            indexer = IndexGenerator(config_path=config_path)
            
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
        logger.error(f"搜索失败: {str(e)}", exc_info=True)
        console.print(f"[bold red]错误: {str(e)}[/bold red]")
        sys.exit(1)


@cli.command()
@click.option('--work-dir', '-d', default=None, 
              help='工作目录（默认使用当前目录生成模拟数据）')
@click.option('--output', '-o', default=None, help='输出目录路径')
@click.option('--count', '-n', default=20, help='生成的模拟文档数量（默认20）')
@click.option('--cache', '--enable-cache', 'use_cache', is_flag=True, 
              help='启用增量扫描缓存')
@click.pass_context
def demo(ctx, work_dir, output, count, use_cache):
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
      稿件索引工具 demo --cache  # 启用缓存
    """
    try:
        config_path = ctx.obj.get('config_path')
        generator = None
        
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
        
        if output is None:
            output = work_dir
        else:
            output = os.path.abspath(output)
            if not os.path.exists(output):
                os.makedirs(output, exist_ok=True)
        
        cache_manager = None
        if use_cache:
            cache_manager = get_cache_manager()
            cache_stats = cache_manager.get_cache_stats()
            console.print(f"[blue]使用缓存: {cache_stats['cache_file']}[/blue]")
        
        console.print("\n[bold]第二步: 扫描文档[/bold]")
        with console.status("[bold green]正在扫描文档...[/bold green]"):
            scanner = DocumentScanner(
                work_dir, 
                config_path=config_path,
                use_cache=use_cache,
                cache_manager=cache_manager
            )
            documents = scanner.scan()
        
        if not documents:
            console.print("[yellow]警告: 未找到任何支持的文档文件[/yellow]")
            return
        
        scan_stats = scanner.get_scan_stats()
        console.print(f"[green]✓ 扫描到 {len(documents)} 个文档[/green]")
        if use_cache:
            console.print(f"  统计: 总数={scan_stats['total_files']}, "
                         f"缓存命中={scan_stats['cached_files']}, "
                         f"新增/修改={scan_stats['new_files']}")
        
        console.print("\n[bold]第三步: 分类文档[/bold]")
        with console.status("[bold green]正在分类文档...[/bold green]"):
            classifier = KeywordClassifier(config_path=config_path)
            classified_docs = classifier.classify_documents(documents)
        
        console.print("[green]✓ 文档分类完成[/green]")
        
        console.print("\n[bold]第四步: 生成索引表[/bold]")
        with console.status("[bold green]正在生成索引表...[/bold green]"):
            indexer = IndexGenerator(config_path=config_path)
            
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
            reporter = StatisticsReporter(config_path=config_path)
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
        logger.error(f"演示失败: {str(e)}", exc_info=True)
        console.print(f"[bold red]错误: {str(e)}[/bold red]")
        sys.exit(1)


@cli.command('config')
@click.option('--show', '-s', is_flag=True, help='显示当前配置')
@click.option('--export', '-e', 'export_path', default=None, 
              type=click.Path(dir_okay=False), help='导出配置到文件')
@click.option('--clear-cache', is_flag=True, help='清空扫描缓存')
@click.option('--cache-info', is_flag=True, help='显示缓存信息')
@click.pass_context
def config_cmd(ctx, show, export_path, clear_cache, cache_info):
    """
    管理配置和缓存
    
    示例：
      稿件索引工具 config --show           # 显示当前配置
      稿件索引工具 config --export my.yaml   # 导出配置到文件
      稿件索引工具 config --clear-cache      # 清空缓存
      稿件索引工具 config --cache-info       # 显示缓存信息
    """
    config_path = ctx.obj.get('config_path')
    config = get_config(config_path)
    
    if show:
        console.print(Panel.fit(
            "[bold blue]当前配置[/bold blue]",
            title="稿件索引工具 - 配置管理"
        ))
        
        console.print("\n[bold]支持的文件扩展名:[/bold]")
        console.print(f"  {', '.join(config.get_supported_extensions())}")
        
        console.print("\n[bold]配置的分类:[/bold]")
        categories = config.get_categories()
        for category, keywords in categories.items():
            console.print(f"  [cyan]{category}[/cyan]: {len(keywords)} 个关键词")
            if len(keywords) > 0:
                console.print(f"    示例: {', '.join(keywords[:5])}")
        
        if config_path:
            console.print(f"\n[bold]配置文件路径:[/bold] {config_path}")
        
        return
    
    if export_path:
        try:
            save_path = config.save_config(export_path)
            console.print(f"[green]✓ 配置已导出到: {save_path}[/green]")
        except Exception as e:
            console.print(f"[bold red]导出配置失败: {str(e)}[/bold red]")
        return
    
    if clear_cache:
        cache_manager = get_cache_manager()
        cache_manager.clear_cache()
        console.print("[green]✓ 缓存已清空[/green]")
        return
    
    if cache_info:
        cache_manager = get_cache_manager()
        cache_stats = cache_manager.get_cache_stats()
        
        console.print(Panel.fit(
            "[bold blue]缓存信息[/bold blue]",
            title="稿件索引工具 - 缓存信息"
        ))
        
        console.print(f"\n[bold]缓存文件路径:[/bold]")
        console.print(f"  {cache_stats['cache_file']}")
        
        console.print(f"\n[bold]缓存统计:[/bold]")
        console.print(f"  缓存条目数: {cache_stats['total_cached_files']}")
        console.print(f"  缓存大小: {cache_stats['total_size_bytes']:,} 字节")
        console.print(f"  创建时间: {cache_stats['created_at']}")
        console.print(f"  最后更新: {cache_stats['updated_at']}")
        console.print(f"  版本: {cache_stats['version']}")
        
        if cache_stats['stats']['last_scan_time']:
            console.print(f"\n[bold]上次扫描:[/bold]")
            console.print(f"  时间: {cache_stats['stats']['last_scan_time']}")
            console.print(f"  扫描总数: {cache_stats['stats']['total_scanned']}")
            console.print(f"  缓存命中: {cache_stats['stats']['total_cached']}")
        
        return
    
    console.print("[yellow]请指定操作选项 (--show, --export, --clear-cache, --cache-info)[/yellow]")
    console.print("运行 '稿件索引工具 config --help' 查看帮助")


if __name__ == '__main__':
    cli()
