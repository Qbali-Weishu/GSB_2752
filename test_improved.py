import sys
sys.path.insert(0, '.')

from src.generator import DocumentGenerator
from src.scanner import DocumentScanner
from src.classifier import KeywordClassifier
from src.indexer import IndexGenerator
from src.statistics import StatisticsReporter

print("="*60)
print("测试改进后的稿件索引管理工具")
print("="*60)

print("\n[1/6] 生成模拟文档...")
generator = DocumentGenerator()
docs = generator.generate_documents('./test_docs_v2', count=30)
print(f"  成功生成 {len(docs)} 个文档")

print("\n[2/6] 扫描文档...")
scanner = DocumentScanner('./test_docs_v2')
scanned = scanner.scan()
print(f"  成功扫描 {len(scanned)} 个文档")

print("\n[3/6] 关键词分类（朴素贝叶斯+关键词匹配）...")
classifier = KeywordClassifier()
classified = classifier.classify_documents(scanned)
print(f"  成功分类 {len(classified)} 个文档")

print("\n[4/6] 生成索引表...")
indexer = IndexGenerator()
csv_path = indexer.generate_index(classified, './test_docs_v2/索引表.csv')
print(f"  索引表已保存到: {csv_path}")

print("\n[5/6] 生成统计报告...")
reporter = StatisticsReporter()
stats_path = reporter.generate_statistics(classified, './test_docs_v2/统计报告.txt')
print(f"  统计报告已保存到: {stats_path}")

print("\n[6/6] 验证结果...")
verification = generator.verify_generation(classified)

print("\n" + "="*60)
print("验证结果")
print("="*60)
print(f"  生成文档数: {verification['total_generated']}")
print(f"  扫描文档数: {verification['total_scanned']}")
print(f"  平均字数统计准确率: {verification['avg_word_accuracy']:.1f}%")
print(f"  分类准确率: {verification['category_accuracy_rate']:.1f}%")

if verification['issues']:
    print(f"\n  发现 {len(verification['issues'])} 个问题:")
    for issue in verification['issues'][:10]:
        if issue['type'] == 'category_mismatch':
            print(f"    - 分类错误: {issue['file']}")
            print(f"      预期: {issue['expected']}，实际: {issue['actual']}")
        else:
            print(f"    - 字数不匹配: {issue['file']}")
            print(f"      预期: {issue['expected']}，实际: {issue['actual']}")
else:
    print("\n  没有发现严重问题")

print("\n" + "="*60)
print("示例文档详情 (前5个)")
print("="*60)
for i, doc in enumerate(classified[:5]):
    print(f"\n  文档 {i+1}:")
    print(f"    文件名: {doc['filename']}")
    print(f"    分类: {doc['category']}")
    print(f"    标签: {', '.join(doc.get('tags', [])[:5])}")
    print(f"    字数: {doc['word_count']}")
    print(f"    修改时间: {doc['create_date']}")
    if 'expected_category' in doc:
        print(f"    预期分类: {doc['expected_category']}")

print("\n" + "="*60)
print("测试完成！")
print("="*60)
