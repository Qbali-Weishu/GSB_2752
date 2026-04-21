import os
import random
import re
from typing import List, Dict, Optional
from datetime import datetime, timedelta
from pathlib import Path

from .config import DEFAULT_GENERATOR_CONFIG, DEFAULT_KEYWORD_RULES


class DocumentGenerator:
    def __init__(self, config: Dict = None):
        self.config = config if config else DEFAULT_GENERATOR_CONFIG
        self.generated_docs = []

        self.lorem_ipsum = [
            "在当今数字化时代，技术创新正在深刻改变我们的生活方式和工作模式。",
            "人工智能、大数据分析和云计算等新兴技术正在各个领域引发革命性的变革。",
            "企业需要不断适应市场变化，通过持续创新来保持竞争优势。",
            "用户体验设计已经成为产品成功的关键因素之一。",
            "数据驱动的决策正在取代传统的经验判断，成为企业管理的主流方式。",
            "团队协作和有效沟通是项目成功的重要保障。",
            "随着全球化进程的加速，跨文化交流变得越来越重要。",
            "可持续发展理念正在深刻影响企业的战略规划和运营模式。",
            "数字化转型已经成为企业生存和发展的必然选择。",
            "创新思维和创业精神是推动社会进步的重要力量。",
            "技术开发需要遵循最佳实践，确保代码质量和系统稳定性。",
            "产品策划需要深入理解用户需求，提供有价值的解决方案。",
            "会议是团队沟通和决策的重要平台，需要高效组织和管理。",
            "营销活动需要精准定位目标用户，传达品牌价值。",
            "新闻稿是企业对外传播的重要渠道，需要专业撰写和发布。",
            "项目管理需要平衡时间、成本和质量三个核心要素。",
            "风险管理是项目成功的关键环节，需要提前识别和应对。",
            "知识管理有助于组织积累和传承宝贵的经验资产。",
            "人才培养是企业长期发展的战略投资。",
            "客户关系管理是维护和提升客户满意度的重要手段。",
            "供应链优化能够显著提升企业的运营效率。",
            "财务分析为企业决策提供重要的数据支持。",
            "人力资源管理需要吸引、发展和保留优秀人才。",
            "企业文化是凝聚团队力量的精神纽带。",
            "战略规划为企业发展指明方向和路径。",
            "流程再造能够显著提升组织的运营效率。",
            "质量管理是企业生存发展的生命线。",
            "创新管理需要建立有效的机制和流程。",
            "变革管理帮助组织顺利适应内外部环境变化。",
            "绩效管理激励员工实现个人和组织目标。",
            "薪酬福利设计需要兼顾内部公平和外部竞争力。",
            "培训开发是提升员工能力的重要途径。",
            "组织设计需要优化结构以提升运营效率。",
            "领导力发展是组织成功的关键因素。",
            "团队建设增强团队凝聚力和协作能力。",
            "沟通管理确保信息在组织内外有效传递。",
            "冲突管理化解矛盾，促进团队和谐发展。",
            "决策管理提升组织决策的质量和效率。",
            "问题解决能力是员工必备的核心技能。",
            "时间管理帮助个人和团队更高效地利用时间。",
            "压力管理维护员工身心健康，提升工作绩效。",
            "情绪管理有助于建立良好的人际关系和工作氛围。",
            "职业规划帮助员工实现个人发展目标。",
            "工作生活平衡是现代职场的重要追求。",
            "远程办公模式正在改变传统的工作方式。",
            "敏捷开发方法论提升软件开发的灵活性和效率。",
            "DevOps实践加速软件交付和质量保障。",
            "微服务架构提升系统的可扩展性和维护性。",
            "容器化技术简化应用部署和管理。",
            "自动化测试提升软件质量和开发效率。",
            "持续集成和持续部署加速软件交付流程。",
            "代码审查提升代码质量和团队协作。",
            "技术债务管理确保系统长期可维护性。",
            "架构设计需要兼顾性能、可扩展性和可维护性。",
            "安全开发实践保护系统和数据安全。",
            "性能优化提升用户体验和系统效率。",
            "可用性设计确保系统稳定可靠运行。",
            "灾备方案保障业务连续性。",
            "数据备份和恢复是数据安全的重要保障。",
            "日志管理有助于问题排查和系统监控。",
            "监控告警确保系统异常及时发现和处理。",
            "容量规划保障系统能够应对未来增长。",
            "成本优化提升资源利用效率。",
            "合规管理确保业务符合法律法规要求。",
            "审计追踪记录系统操作和数据变更。",
            "访问控制保护敏感数据和资源。",
            "加密技术保障数据传输和存储安全。",
            "身份认证和授权确保系统访问安全。",
            "漏洞管理及时发现和修复安全漏洞。",
            "安全培训提升员工安全意识。",
            "应急响应预案保障安全事件及时处理。",
            "业务影响分析评估风险对业务的影响。",
            "风险评估识别和量化潜在风险。",
            "控制措施降低风险发生概率和影响。",
            "风险监控持续跟踪风险状态。",
            "风险沟通确保相关方了解风险情况。",
            "风险文化培养组织的风险意识。",
            "合规审查确保业务符合监管要求。",
            "合同管理规范商业合作关系。",
            "知识产权保护企业创新成果。",
            "数据隐私保护遵守相关法律法规。",
            "伦理规范指导员工行为。",
            "社会责任体现企业的社会价值。",
            "环境保护践行可持续发展理念。",
        ]

    def generate_documents(
        self, 
        output_dir: str, 
        count: int = 10,
        categories: List[str] = None
    ) -> List[Dict]:
        if not os.path.exists(output_dir):
            os.makedirs(output_dir, exist_ok=True)
        
        if categories is None:
            categories = list(DEFAULT_KEYWORD_RULES.keys())
        
        self.generated_docs = []
        
        for i in range(count):
            category = random.choice(categories)
            doc_info = self._generate_single_document(output_dir, i, category)
            self.generated_docs.append(doc_info)
        
        return self.generated_docs

    def _generate_single_document(
        self, 
        output_dir: str, 
        index: int,
        category: str
    ) -> Dict:
        keywords = DEFAULT_KEYWORD_RULES.get(category, [])
        
        title_keyword = random.choice(keywords) if keywords else "文档"
        title = f"{category}_{title_keyword}_{index+1:03d}"
        
        min_words = self.config.get('min_word_count', 300)
        max_words = self.config.get('max_word_count', 2000)
        target_word_count = random.randint(min_words, max_words)
        
        content = self._generate_content(category, keywords, target_word_count)
        
        file_ext = random.choice(['.txt', '.md'])
        filename = f"{title}{file_ext}"
        file_path = os.path.join(output_dir, filename)
        
        with open(file_path, 'w', encoding='utf-8') as f:
            if file_ext == '.md':
                f.write(f"# {title}\n\n")
            f.write(content)
        
        date_range = self.config.get('date_range', {
            'start': datetime(2024, 1, 1),
            'end': datetime.now()
        })
        create_date = self._random_date(
            date_range.get('start', datetime(2024, 1, 1)),
            date_range.get('end', datetime.now())
        )
        
        self._set_file_timestamp(file_path, create_date)
        
        word_count = self._count_words(content)
        
        return {
            'file_path': file_path,
            'filename': filename,
            'file_ext': file_ext,
            'title': title,
            'word_count': word_count,
            'create_date': create_date,
            'month': create_date.strftime('%Y-%m'),
            'expected_category': category,
            'expected_keywords': keywords[:5] if keywords else []
        }

    def _generate_content(
        self, 
        category: str, 
        keywords: List[str],
        target_word_count: int
    ) -> str:
        content_parts = []
        
        intro_sentences = [
            f"本文档主要讨论{category}相关的内容。",
            f"在当今快速发展的商业环境中，{category}变得越来越重要。",
            f"随着技术的不断进步，{category}的重要性日益凸显。",
            f"本文将深入探讨{category}的各个方面。",
            f"理解{category}对于企业的成功至关重要。",
        ]
        content_parts.append(random.choice(intro_sentences))
        
        used_keywords = set()
        approx_chars_needed = target_word_count * 2
        
        while len(''.join(content_parts)) < approx_chars_needed:
            if keywords and random.random() < 0.3:
                keyword = random.choice(keywords)
                if keyword not in used_keywords:
                    used_keywords.add(keyword)
                    keyword_sentences = [
                        f"特别是在{keyword}方面，我们需要投入更多的关注。",
                        f"{keyword}是{category}中的一个重要组成部分。",
                        f"通过优化{keyword}，我们可以显著提升整体效率。",
                        f"理解{keyword}的核心概念对于掌握{category}至关重要。",
                        f"{keyword}的发展趋势正在改变整个行业格局。",
                    ]
                    content_parts.append(random.choice(keyword_sentences))
            
            if self.lorem_ipsum:
                content_parts.append(random.choice(self.lorem_ipsum))
        
        content = ''.join(content_parts)
        
        approx_current_chars = len(content)
        approx_target_chars = target_word_count * 2
        
        if approx_current_chars < approx_target_chars:
            while len(content) < approx_target_chars and self.lorem_ipsum:
                content += random.choice(self.lorem_ipsum)
        elif approx_current_chars > approx_target_chars * 1.5:
            while len(content) > approx_target_chars * 1.2 and len(content) > 100:
                last_period = content.rfind('。')
                if last_period > 0:
                    content = content[:last_period + 1]
                else:
                    break
        
        return content

    def _count_words(self, content: str) -> int:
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
                if not in_english:
                    count += 1
                    in_english = True
            else:
                in_english = False
        
        return count

    def _random_date(self, start_date: datetime, end_date: datetime) -> datetime:
        time_delta = end_date - start_date
        random_days = random.randint(0, time_delta.days)
        random_seconds = random.randint(0, 24 * 60 * 60 - 1)
        
        return start_date + timedelta(days=random_days, seconds=random_seconds)

    def _set_file_timestamp(self, file_path: str, date: datetime):
        timestamp = date.timestamp()
        
        try:
            os.utime(file_path, (timestamp, timestamp))
        except:
            pass

    def get_generated_docs(self) -> List[Dict]:
        return self.generated_docs

    def get_generated_count(self) -> int:
        return len(self.generated_docs)

    def verify_generation(self, scanned_docs: List[Dict]) -> Dict:
        verification_results = {
            'total_generated': len(self.generated_docs),
            'total_scanned': len(scanned_docs),
            'word_count_accuracy': [],
            'category_accuracy': [],
            'issues': []
        }
        
        generated_map = {doc['file_path']: doc for doc in self.generated_docs}
        
        for scanned_doc in scanned_docs:
            file_path = scanned_doc.get('file_path')
            
            if file_path in generated_map:
                generated_doc = generated_map[file_path]
                
                expected_words = generated_doc.get('word_count', 0)
                actual_words = scanned_doc.get('word_count', 0)
                
                if expected_words > 0:
                    word_accuracy = min(actual_words, expected_words) / max(expected_words, 1) * 100
                    verification_results['word_count_accuracy'].append(word_accuracy)
                    
                    if word_accuracy < 80:
                        verification_results['issues'].append({
                            'file': file_path,
                            'type': 'word_count_mismatch',
                            'expected': expected_words,
                            'actual': actual_words,
                            'accuracy': word_accuracy
                        })
                
                actual_category = scanned_doc.get('category', '未分类')
                expected_category = generated_doc.get('expected_category', '')
                
                if expected_category:
                    category_correct = actual_category == expected_category
                    verification_results['category_accuracy'].append(1 if category_correct else 0)
                    
                    if not category_correct:
                        verification_results['issues'].append({
                            'file': file_path,
                            'type': 'category_mismatch',
                            'expected': expected_category,
                            'actual': actual_category
                        })
        
        if verification_results['word_count_accuracy']:
            verification_results['avg_word_accuracy'] = sum(
                verification_results['word_count_accuracy']
            ) / len(verification_results['word_count_accuracy'])
        else:
            verification_results['avg_word_accuracy'] = 0
        
        if verification_results['category_accuracy']:
            verification_results['category_accuracy_rate'] = sum(
                verification_results['category_accuracy']
            ) / len(verification_results['category_accuracy']) * 100
        else:
            verification_results['category_accuracy_rate'] = 0
        
        return verification_results
