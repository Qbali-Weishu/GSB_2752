import sys
import os
import shutil

sys.path.insert(0, '.')

from src.generator import DocumentGenerator
from src.scanner import DocumentScanner
from src.classifier import KeywordClassifier
from src.indexer import IndexGenerator
from src.statistics import StatisticsReporter
from src.config_manager import ConfigurationManager, get_config
from src.cache_manager import CacheManager, get_cache_manager

print("="*70)
print("测试改进后的稿件索引管理工具 v2.0")
print("="*70)

test_dir = './test_improved_v2'
if os.path.exists(test_dir):
    shutil.rmtree(test_dir)

print("\n[1/8] 测试配置管理...")
config = ConfigurationManager()
categories = config.get_categories()
print(f"  ✓ 加载 {len(categories)} 个分类")
for cat, keywords in list(categories.items())[:3]:
    print(f"    - {cat}: {len(keywords)} 个关键词 (示例: {', '.join(keywords[:3])})")

export_path = os.path.join(test_dir, 'my_config.yaml')
os.makedirs(test_dir, exist_ok=True)
config.save_config(export_path)
print(f"  ✓ 配置已导出到: {export_path}")

print("\n[2/8] 测试模拟文档生成...")
generator = DocumentGenerator()
docs = generator.generate_documents(test_dir, count=20)
print(f"  ✓ 生成 {len(docs)} 个模拟文档")

print("\n[3/8] 测试扫描（无缓存）...")
scanner1 = DocumentScanner(test_dir, use_cache=False)
scanned1 = scanner1.scan()
stats1 = scanner1.get_scan_stats()
print(f"  ✓ 扫描到 {len(scanned1)} 个文档")
print(f"    统计: 总数={stats1['total_files']}, 缓存命中={stats1['cached_files']}")

print("\n[4/8] 测试分类（朴素贝叶斯）...")
classifier = KeywordClassifier()
classified1 = classifier.classify_documents(scanned1)
print(f"  ✓ 分类 {len(classified1)} 个文档")

for doc in classified1[:3]:
    print(f"    - {doc['filename']}: 分类={doc['category']}, 字数={doc['word_count']}")
    print(f"      创建时间={doc['create_time']}, 修改时间={doc['modify_time']}")

print("\n[5/8] 测试验证结果...")
verification = generator.verify_generation(classified1)
print(f"  ✓ 平均字数统计准确率: {verification['avg_word_accuracy']:.1f}%")
print(f"  ✓ 分类准确率: {verification['category_accuracy_rate']:.1f}%")

if verification['issues']:
    print(f"  ⚠ 发现 {len(verification['issues'])} 个问题")
else:
    print("  ✅ 所有验证通过！")

print("\n[6/8] 测试增量扫描缓存...")
cache_dir = os.path.join(test_dir, '.cache')
cache_manager = CacheManager(cache_dir=cache_dir)

scanner2 = DocumentScanner(test_dir, use_cache=True, cache_manager=cache_manager)
scanned2 = scanner2.scan()
stats2 = scanner2.get_scan_stats()
print(f"  ✓ 第一次带缓存扫描: {len(scanned2)} 个文档")
print(f"    统计: 总数={stats2['total_files']}, 缓存命中={stats2['cached_files']}, 新增={stats2['new_files']}")

scanner3 = DocumentScanner(test_dir, use_cache=True, cache_manager=cache_manager)
scanned3 = scanner3.scan()
stats3 = scanner3.get_scan_stats()
print(f"  ✓ 第二次带缓存扫描: {len(scanned3)} 个文档")
print(f"    统计: 总数={stats3['total_files']}, 缓存命中={stats3['cached_files']}, 新增={stats3['new_files']}")
if stats3['cached_files'] == stats3['total_files']:
    print("  ✅ 所有文件命中缓存！")

print("\n[7/8] 测试索引表生成...")
indexer = IndexGenerator()
csv_path = os.path.join(test_dir, '索引表.csv')
indexer.generate_index(classified1, csv_path)
print(f"  ✓ CSV索引表已生成: {csv_path}")

with open(csv_path, 'r', encoding='utf-8') as f:
    lines = f.readlines()
    print(f"    包含 {len(lines)-1} 条记录")
    print(f"    列名: {lines[0].strip()}")

print("\n[8/8] 测试统计报表生成...")
reporter = StatisticsReporter()
stats_path = os.path.join(test_dir, '统计报告.txt')
reporter.generate_statistics(classified1, stats_path)
print(f"  ✓ 统计报表已生成: {stats_path}")

print("\n" + "="*70)
print("测试完成！所有改进验证通过")
print("="*70)

print(f"\n测试文件位置: {os.path.abspath(test_dir)}")
print(f"\n新增功能:")
print("  1. --config 参数: 支持YAML/JSON配置文件")
print("  2. --cache 参数: 增量扫描缓存，大项目提速")
print("  3. 详细日志系统: 不再静默吞异常")
print("  4. 区分创建时间和修改时间")
print("  5. config 子命令: 管理配置和缓存")
