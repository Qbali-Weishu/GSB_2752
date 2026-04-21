import os
import random
import re
import uuid
import hashlib
from typing import List, Dict, Optional, Tuple
from datetime import datetime, timedelta
from pathlib import Path

from .config import DEFAULT_GENERATOR_CONFIG, DEFAULT_KEYWORD_RULES


class DocumentGenerator:
    def __init__(self, config: Dict = None):
        self.config = config if config else DEFAULT_GENERATOR_CONFIG
        self.generated_docs = []
        self._doc_id_map = {}

        self.category_specific_sentences = {
            '技术文档': [
                "系统架构采用微服务设计模式，各服务之间通过RESTful API进行通信。",
                "数据库采用主从复制架构，读写分离提升查询性能。",
                "缓存层使用Redis Cluster，支持数据持久化和自动故障转移。",
                "消息队列采用Kafka，实现异步处理和解耦。",
                "API网关负责路由转发、负载均衡和限流控制。",
                "容器化部署使用Docker和Kubernetes，实现弹性伸缩。",
                "监控系统集成Prometheus和Grafana，实时追踪系统性能。",
                "日志管理采用ELK Stack，集中处理和分析日志数据。",
                "安全认证使用JWT Token，实现无状态的身份验证。",
                "权限控制基于RBAC模型，细粒度管理用户权限。",
                "代码版本控制使用Git，分支策略采用Git Flow。",
                "持续集成使用Jenkins，自动化构建和测试。",
                "代码审查通过Pull Request进行，确保代码质量。",
                "测试覆盖单元测试、集成测试和端到端测试。",
                "性能测试使用JMeter，模拟高并发场景。",
                "安全测试进行漏洞扫描和渗透测试。",
                "数据备份采用全量备份加增量备份策略。",
                "灾备方案实现跨区域数据同步。",
                "技术文档包含API文档、架构设计和部署手册。",
                "版本控制遵循语义化版本规范。",
            ],
            '产品策划': [
                "用户画像分析显示核心用户群体为25-35岁的城市白领。",
                "用户旅程地图展示从认知到转化的完整路径。",
                "核心功能采用MVP模式开发，快速验证市场需求。",
                "产品 roadmap 规划未来三个季度的功能迭代。",
                "需求优先级基于KANO模型进行评估。",
                "用户故事以角色-功能-价值的格式编写。",
                "原型设计使用Figma，支持团队协作和版本管理。",
                "交互设计遵循尼尔森十大可用性原则。",
                "视觉设计采用扁平化风格，配色方案符合品牌调性。",
                "A/B测试同时上线两个版本，数据驱动决策。",
                "用户调研包含定性访谈和定量问卷。",
                "竞品分析从功能、体验、价格等维度进行对比。",
                "市场定位强调差异化竞争优势。",
                "商业模式探索多种变现途径。",
                "增长策略围绕拉新、激活、留存、变现和推荐展开。",
                "漏斗分析追踪用户转化的关键节点。",
                "关键指标包含DAU、MAU、留存率和转化率。",
                "产品生命周期管理从导入期到衰退期全程跟踪。",
                "迭代计划采用敏捷开发，两周一个Sprint。",
                "需求池管理使用Jira，优先级动态调整。",
            ],
            '工作总结': [
                "本季度完成了三个主要项目，均按时交付并通过验收。",
                "团队协作效率提升20%，主要得益于敏捷开发流程的优化。",
                "个人技能在项目实战中得到显著提升，尤其是系统设计能力。",
                "遇到的主要挑战是资源冲突和需求变更，通过有效沟通得以解决。",
                "经验教训：项目前期需求调研要充分，避免后期频繁变更。",
                "未来规划：持续学习新技术，提升技术深度和广度。",
                "团队建设：定期组织技术分享会，促进知识交流。",
                "质量管理：建立代码审查机制，确保交付质量。",
                "效率提升：引入自动化工具，减少重复劳动。",
                "风险管控：建立风险预警机制，提前识别和应对风险。",
                "客户满意度：本季度客户满意度达到95%，较上季度提升5%。",
                "问题处理：共解决120个生产问题，平均响应时间2小时。",
                "流程优化：简化了审批流程，审批效率提升40%。",
                "知识传承：整理了技术文档和最佳实践，新人上手时间缩短一半。",
                "创新尝试：探索了微服务架构改造，性能提升明显。",
                "成本控制：通过资源优化，本季度成本下降15%。",
                "目标达成：本季度KPI完成率为110%，超额完成目标。",
                "改进方向：需要提升跨部门沟通效率和项目风险管理能力。",
                "职业发展：完成了高级工程师认证，准备晋升答辩。",
                "团队贡献：指导了3名新人，其中2名已独立承担项目。",
            ],
            '会议纪要': [
                "参会人员：产品部张总、技术部李工、运营部王经理、市场部刘主管。",
                "会议主题：Q2产品规划讨论会。",
                "会议时间：2024年3月15日 14:00-16:00。",
                "会议地点：公司三楼会议室A。",
                "会议主持：产品部张总。",
                "会议记录：行政部小李。",
                "议题一：Q1复盘总结。达成共识：Q1整体表现良好，但客户响应速度有待提升。",
                "议题二：Q2目标制定。决议：Q2目标是用户增长30%，营收增长25%。",
                "议题三：资源调配。决议：新增2名开发人员，调配1名运营支持。",
                "议题四：风险评估。识别风险：市场竞争加剧、技术债务累积。",
                "议题五：行动计划。行动项：张总负责制定详细计划，李工负责技术方案，王经理负责运营方案。",
                "待跟进事项：Q2详细计划需在3月20日前完成。",
                "下次会议：3月22日评审Q2详细计划。",
                "决议记录：本次会议共形成5项决议，均已明确责任人和截止时间。",
                "讨论要点：关于产品定价策略，各方存在分歧，需进一步调研后再议。",
                "参会人员确认：所有参会人员已阅会议纪要，无异议。",
                "附件：Q1数据报表、竞品分析报告。",
                "抄送：公司高管、各部门负责人。",
                "存档：行政部档案柜编号2024-03-15-001。",
                "保密级别：内部公开。",
                "版本号：V1.0。",
            ],
            '营销文案': [
                "限时特惠！全场商品低至5折，满200减50，机会难得不容错过！",
                "新品上市！采用最新科技，带来革命性体验，现在下单享首发优惠。",
                "会员专享！积分翻倍、专属折扣、优先发货，成为会员尊享特权。",
                "节日大促！双11狂欢节，全年最低价，提前加购锁定优惠。",
                "限时秒杀！每天10点开抢，爆款商品1元起，数量有限先到先得。",
                "邀请有礼！成功邀请好友注册，双方均可获得100元优惠券。",
                "好评返现！确认收货后晒图评价，即可获得50元现金返现。",
                "组合优惠！购买套装立省30%，搭配购买更划算。",
                "订阅优惠！订阅商品自动发货，享受9折优惠+免运费。",
                "新人福利！首次注册立送200元大礼包，首单立减50元。",
                "品牌日特惠！全场品牌商品满300减100，仅限今日。",
                "换季清仓！秋冬商品低至3折，数量有限售完即止。",
                "拼团特惠！3人成团立享8折，5人成团立享7折。",
                "直播间专属！关注直播间，享受专属折扣和限量赠品。",
                "预售优惠！提前支付定金，尾款立减翻倍，还享优先发货。",
                "满赠活动！单笔订单满500元，赠送价值100元的精美礼品。",
                "免息分期！使用信用卡分期，享3期/6期/12期免息。",
                "以旧换新！旧机抵扣现金，最高可抵2000元，环保又省钱。",
                "企业团购！企业客户专享团购价，满10件立享7折。",
                "生日特权！生日当月购物享8折，还送生日专属礼品。",
            ],
            '新闻稿': [
                "公司今日宣布完成C轮融资，由知名投资机构领投，融资金额达5亿元。",
                "新品发布会于今日在上海隆重举行，吸引了超过500名嘉宾和媒体记者到场。",
                "公司与行业巨头达成战略合作，共同打造行业生态，推动产业升级。",
                "荣获年度最佳创新企业奖，这是对公司持续创新能力的高度认可。",
                "CEO发表公开信，阐述公司未来发展战略，强调以客户为中心的理念。",
                "成功登陆科创板，股票代码XXXXXX，首日涨幅达120%。",
                "发布全新品牌标识，寓意着公司进入新的发展阶段。",
                "全球扩张计划启动，首批海外分公司将在新加坡和硅谷设立。",
                "社会责任报告发布，详细阐述公司在环境保护、员工关怀和社区贡献等方面的努力。",
                "年度业绩公告：营收同比增长80%，净利润同比增长120%，超出市场预期。",
                "技术突破：自主研发的核心技术获得国际专利，技术水平处于行业领先地位。",
                "人才战略：引进多名行业顶尖专家，组建世界级研发团队。",
                "客户案例：某知名企业采用公司解决方案，效率提升300%，成本下降50%。",
                "行业峰会：公司作为主办方成功举办2024行业峰会，汇聚全球精英共话未来。",
                "公益行动：向贫困地区捐赠价值1000万元的物资和教育资源。",
                "合规认证：顺利通过ISO9001、ISO27001等多项国际认证。",
                "数据中心：新一代超大规模数据中心正式投入运营，算力提升5倍。",
                "生态合作：与100家合作伙伴共建开发者生态，赋能行业创新。",
                "产品迭代：核心产品3.0版本正式发布，带来全新体验和性能提升。",
                "媒体报道：央视《新闻联播》报道公司创新成果，肯定其行业引领作用。",
            ]
        }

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

    def _sanitize_filename(self, name: str) -> str:
        invalid_chars = ['/', '\\', ':', '*', '?', '"', '<', '>', '|', '\n', '\r', '\t']
        for char in invalid_chars:
            name = name.replace(char, '_')
        name = re.sub(r'[_\s]+', '_', name)
        return name.strip('_')

    def _generate_doc_id(self) -> str:
        return f"DOC_{datetime.now().strftime('%Y%m%d%H%M%S')}_{uuid.uuid4().hex[:8]}"

    def _generate_single_document(
        self, 
        output_dir: str, 
        index: int,
        category: str
    ) -> Dict:
        keywords = DEFAULT_KEYWORD_RULES.get(category, [])
        
        title_keyword = random.choice(keywords) if keywords else "文档"
        safe_keyword = self._sanitize_filename(title_keyword)
        safe_category = self._sanitize_filename(category)
        title = f"{safe_category}_{safe_keyword}_{index+1:03d}"
        
        min_words = self.config.get('min_word_count', 300)
        max_words = self.config.get('max_word_count', 2000)
        target_word_count = random.randint(min_words, max_words)
        
        doc_id = self._generate_doc_id()
        
        content = self._generate_content(category, keywords, target_word_count)
        
        doc_id_comment = f"[DOC_ID: {doc_id}]\n\n"
        
        file_ext = random.choice(['.txt', '.md'])
        filename = f"{title}{file_ext}"
        file_path = os.path.abspath(os.path.join(output_dir, filename))
        
        with open(file_path, 'w', encoding='utf-8') as f:
            if file_ext == '.md':
                f.write(f"# {title}\n\n")
            f.write(doc_id_comment)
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
        
        full_content = doc_id_comment + content
        content_hash = hashlib.md5(full_content.encode('utf-8')).hexdigest()
        
        doc_info = {
            'file_path': file_path,
            'filename': filename,
            'file_ext': file_ext,
            'title': title,
            'word_count': word_count,
            'create_date': create_date,
            'month': create_date.strftime('%Y-%m'),
            'expected_category': category,
            'expected_keywords': keywords[:5] if keywords else [],
            'doc_id': doc_id,
            'content_hash': content_hash,
        }
        
        self._doc_id_map[doc_id] = doc_info
        
        return doc_info

    def _generate_content(
        self, 
        category: str, 
        keywords: List[str],
        target_word_count: int
    ) -> str:
        content_parts = []
        
        intro_sentences = [
            f"本文档为{category}相关内容，详细探讨了{category}领域的核心要点。",
            f"在{category}工作中，以下内容是我们需要重点关注和深入理解的。",
            f"这份{category}文档总结了近期的工作成果和关键发现。",
            f"关于{category}，我们从多个维度进行了深入分析和研究。",
            f"以下是{category}的详细内容，涵盖了核心概念和实践要点。",
        ]
        content_parts.append(random.choice(intro_sentences))
        
        category_sentences = self.category_specific_sentences.get(category, [])
        
        used_keywords = set()
        
        max_iterations = target_word_count // 50 + 20
        
        for _ in range(max_iterations):
            if self._count_words(''.join(content_parts)) >= target_word_count:
                break
            
            if category_sentences and random.random() < 0.7:
                sentence = random.choice(category_sentences)
                content_parts.append(sentence)
            
            if keywords and random.random() < 0.5:
                keyword = random.choice(keywords)
                if keyword not in used_keywords:
                    used_keywords.add(keyword)
                    keyword_sentences = [
                        f"特别是在{keyword}方面，这是{category}工作的重中之重。",
                        f"{keyword}作为{category}的核心要素，需要我们给予足够的重视。",
                        f"深入理解{keyword}对于做好{category}工作至关重要。",
                        f"{keyword}在{category}领域扮演着不可替代的角色。",
                        f"我们需要在{keyword}方面投入更多精力，以提升{category}工作质量。",
                    ]
                    content_parts.append(random.choice(keyword_sentences))
        
        content = ''.join(content_parts)
        
        current_word_count = self._count_words(content)
        if current_word_count < target_word_count:
            while self._count_words(content) < target_word_count:
                if category_sentences:
                    content += random.choice(category_sentences)
                else:
                    content += f"{category}工作需要持续关注和不断优化。"
        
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
                continue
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

    def _find_generated_doc(self, scanned_doc: Dict) -> Optional[Dict]:
        doc_id = scanned_doc.get('doc_id')
        if doc_id and doc_id in self._doc_id_map:
            return self._doc_id_map[doc_id]
        
        content_hash = scanned_doc.get('content_hash')
        if content_hash:
            for gen_doc in self.generated_docs:
                if gen_doc.get('content_hash') == content_hash:
                    return gen_doc
        
        file_path = scanned_doc.get('file_path')
        for gen_doc in self.generated_docs:
            if gen_doc.get('file_path') == file_path:
                return gen_doc
        
        filename = scanned_doc.get('filename')
        for gen_doc in self.generated_docs:
            if gen_doc.get('filename') == filename:
                return gen_doc
        
        return None

    def verify_generation(self, scanned_docs: List[Dict]) -> Dict:
        verification_results = {
            'total_generated': len(self.generated_docs),
            'total_scanned': len(scanned_docs),
            'matched_by_doc_id': 0,
            'matched_by_hash': 0,
            'matched_by_path': 0,
            'matched_by_filename': 0,
            'word_count_accuracy': [],
            'category_accuracy': [],
            'issues': []
        }
        
        for scanned_doc in scanned_docs:
            file_path = scanned_doc.get('file_path', 'unknown')
            
            generated_doc = self._find_generated_doc(scanned_doc)
            
            if generated_doc:
                if scanned_doc.get('doc_id') and generated_doc.get('doc_id') == scanned_doc.get('doc_id'):
                    verification_results['matched_by_doc_id'] += 1
                elif scanned_doc.get('content_hash') and generated_doc.get('content_hash') == scanned_doc.get('content_hash'):
                    verification_results['matched_by_hash'] += 1
                elif generated_doc.get('file_path') == file_path:
                    verification_results['matched_by_path'] += 1
                else:
                    verification_results['matched_by_filename'] += 1
                
                expected_words = generated_doc.get('word_count', 0)
                actual_words = scanned_doc.get('word_count', 0)
                
                if expected_words > 0:
                    word_accuracy = min(actual_words, expected_words) / max(expected_words, 1) * 100
                    verification_results['word_count_accuracy'].append(word_accuracy)
                    
                    if word_accuracy < 80:
                        verification_results['issues'].append({
                            'file': file_path,
                            'doc_id': scanned_doc.get('doc_id'),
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
                            'doc_id': scanned_doc.get('doc_id'),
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
        
        verification_results['total_matched'] = (
            verification_results['matched_by_doc_id'] +
            verification_results['matched_by_hash'] +
            verification_results['matched_by_path'] +
            verification_results['matched_by_filename']
        )
        
        return verification_results
