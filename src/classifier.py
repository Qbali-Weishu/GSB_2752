import os
import re
import math
from typing import List, Dict, Optional, Tuple
from collections import Counter, defaultdict
from pathlib import Path

try:
    import yaml
    HAS_YAML = True
except ImportError:
    HAS_YAML = False

from .config_manager import get_config, get_logger

logger = get_logger('doc_indexer.classifier')


STOP_WORDS = {
    '的', '了', '是', '在', '和', '与', '或', '这', '那', '有', '为',
    '以', '于', '上', '下', '中', '个', '及', '等', '并', '其', '他',
    '她', '它', '们', '这个', '那个', '这些', '那些', '可以', '能够',
    '需要', '应该', '必须', '可能', '会', '要', '就', '才', '也', '都',
    '还', '又', '再', '很', '更', '最', '太', '非常', '特别', '比较',
    '相当', '几乎', '已经', '正在', '将要', '曾经', '一直', '总是',
    '有时', '偶尔', '经常', '通常', '一般', '大部分', '很多', '许多',
    '少数', '几个', '一些', '任何', '所有', '全部', '部分', '某些',
    '其他', '另外', '此外', '同时', '然而', '因此', '所以', '因为',
    '但是', '不过', '虽然', '尽管', '即使', '如果', '除非', '只要',
    '只有', '无论', '不管', '不管', '不论', '不管', '由于', '鉴于',
    '关于', '对于', '至于', '按照', '根据', '通过', '经过', '随着',
    '从', '到', '在', '把', '被', '给', '向', '跟', '同', '比', '用',
    '拿', '靠', '往', '朝', '向', '自', '由', '除了', '包括', '包含',
    '涉及', '关于', '有关', '相关', '相应', '相应的', '等等', '之类',
    '什么', '怎么', '如何', '为什么', '哪', '谁', '多少', '几',
    '一', '二', '三', '四', '五', '六', '七', '八', '九', '十',
    '第一', '第二', '第三', '首先', '其次', '最后', '最终', '终于',
    '其实', '实际上', '事实上', '确实', '的确', '真的', '实在',
    '简直', '几乎', '差不多', '大约', '大概', '也许', '可能', '或许',
    '大概', '大约', '左右', '上下', '以上', '以下', '以内', '以外',
    '之前', '之后', '以前', '以后', '现在', '目前', '当前', '如今',
    '今天', '明天', '昨天', '今年', '明年', '去年', '本月', '上月',
    '本周', '上周', '本周', '每天', '每月', '每年', '经常', '时常',
    '提升', '提高', '增加', '减少', '改善', '优化', '改进', '完善',
    '效率', '效果', '效益', '成果', '结果', '团队', '组织', '企业',
    '公司', '机构', '部门', '项目', '产品', '服务', '客户', '用户',
    '我们', '你们', '他们', '它', '我', '你', '他', '她',
    '问题', '挑战', '目标', '任务', '工作', '事情', '情况', '状态',
    '重要', '关键', '主要', '核心', '重要的', '关键的', '主要的',
    '需要', '需求', '要求', '必须', '必要', '重要', '关键', '核心',
    '可以', '能够', '可能', '会', '要', '想', '希望', '期望', '期待',
    '进行', '开展', '实施', '执行', '完成', '实现', '达到', '取得',
    '通过', '利用', '使用', '采用', '应用', '运用', '发挥', '展现',
    '提供', '给予', '支持', '帮助', '协助', '促进', '推动', '推进',
    '加强', '强化', '深化', '优化', '改进', '完善', '提升', '提高',
    '发展', '成长', '进步', '前进', '创新', '创造', '开发', '建设',
    '管理', '运营', '运作', '操作', '控制', '监督', '监控', '检查',
    '分析', '研究', '评估', '评价', '判断', '决策', '选择', '确定',
    '计划', '规划', '安排', '布置', '分配', '协调', '沟通', '交流',
    '合作', '协作', '配合', '支持', '帮助', '协助', '服务', '保障',
    '确保', '保证', '保障', '维护', '保护', '保持', '维持', '坚持',
    '持续', '继续', '不断', '逐步', '逐渐', '慢慢', '快速', '迅速',
    '及时', '按时', '按期', '准时', '提前', '延后', '延迟', '暂停',
    '开始', '启动', '结束', '完成', '终止', '停止', '继续', '恢复',
    '增加', '减少', '扩大', '缩小', '扩展', '收缩', '增强', '减弱',
    '提高', '降低', '上升', '下降', '增长', '减少', '改善', '恶化',
    '好', '坏', '优', '劣', '高', '低', '多', '少', '大', '小',
    '新', '旧', '老', '年轻', '古老', '现代', '传统', '先进', '落后',
    '快', '慢', '早', '晚', '长', '短', '宽', '窄', '高', '低',
    '深', '浅', '厚', '薄', '重', '轻', '硬', '软', '强', '弱',
    '美', '丑', '好', '坏', '善', '恶', '真', '假', '虚', '实',
    '对', '错', '是', '非', '正', '反', '前', '后', '左', '右',
    '上', '下', '里', '外', '内', '中', '东', '西', '南', '北',
}


class NaiveBayesClassifier:
    def __init__(self, smoothing: float = 1.0):
        self.smoothing = smoothing
        self.class_priors = {}
        self.word_counts = defaultdict(Counter)
        self.vocabularies = set()
        self.total_words_per_class = defaultdict(int)
        
    def train(self, documents: List[Dict[str, List[str]]], labels: List[str]):
        try:
            for doc, label in zip(documents, labels):
                words = doc.get('words', [])
                self.class_priors[label] = self.class_priors.get(label, 0) + 1
                
                for word in words:
                    self.word_counts[label][word] += 1
                    self.vocabularies.add(word)
                    self.total_words_per_class[label] += 1
            
            total_docs = len(documents)
            for label in self.class_priors:
                self.class_priors[label] = self.class_priors[label] / total_docs
            
            logger.info(f"朴素贝叶斯分类器训练完成: {len(self.class_priors)} 个分类, {len(self.vocabularies)} 个词汇")
        except Exception as e:
            logger.error(f"训练朴素贝叶斯分类器失败: {str(e)}")
            raise
    
    def predict(self, document: Dict[str, List[str]]) -> Tuple[str, Dict[str, float]]:
        try:
            words = document.get('words', [])
            class_scores = {}
            
            vocab_size = len(self.vocabularies)
            
            for label in self.class_priors:
                score = math.log(self.class_priors[label])
                
                for word in words:
                    word_count = self.word_counts[label].get(word, 0)
                    total_words = self.total_words_per_class[label]
                    
                    smoothed_prob = (word_count + self.smoothing) / (total_words + self.smoothing * vocab_size)
                    score += math.log(smoothed_prob)
                
                class_scores[label] = score
            
            if not class_scores:
                return '未分类', {}
            
            max_score = max(class_scores.values())
            exp_scores = {label: math.exp(score - max_score) for label, score in class_scores.items()}
            total_exp = sum(exp_scores.values())
            probabilities = {label: score / total_exp for label, score in exp_scores.items()}
            
            predicted_label = max(probabilities, key=probabilities.get)
            return predicted_label, probabilities
            
        except Exception as e:
            logger.error(f"预测分类失败: {str(e)}")
            return '未分类', {}


class KeywordClassifier:
    def __init__(self, keyword_rules: Dict[str, List[str]] = None, config_path: str = None):
        self.config_path = config_path
        self.config = get_config(config_path)
        self.stop_words = STOP_WORDS.union(self.config.get_stop_words())
        
        if keyword_rules:
            self.keyword_rules = keyword_rules
        else:
            self.keyword_rules = self.config.get_categories()
        
        self._build_keyword_index()
        self._train_naive_bayes()
        
        logger.info(f"关键词分类器初始化完成: {len(self.keyword_rules)} 个分类")

    def _load_config(self) -> Dict[str, List[str]]:
        if not HAS_YAML:
            logger.warning("未安装PyYAML，无法读取配置文件，使用默认关键词规则")
            return self.config.get_categories()
        
        config_path = Path(self.config_path) if self.config_path else None
        if config_path and not config_path.exists():
            return self.config.get_categories()
        
        try:
            if config_path:
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = yaml.safe_load(f)
                
                if config and 'categories' in config:
                    logger.info(f"从配置文件加载分类规则: {len(config['categories'])} 个分类")
                    return config['categories']
            
            return self.config.get_categories()
        except Exception as e:
            logger.error(f"读取配置文件失败: {str(e)}，使用默认关键词规则")
            return self.config.get_categories()
    
    def _build_keyword_index(self):
        self.keyword_to_category = {}
        self.category_keywords = {}
        
        for category, keywords in self.keyword_rules.items():
            category_lower = category.lower()
            self.category_keywords[category_lower] = []
            
            for keyword in keywords:
                if keyword and keyword.strip():
                    keyword_lower = keyword.strip().lower()
                    
                    if keyword_lower in self.stop_words:
                        continue
                    
                    if keyword_lower not in self.keyword_to_category:
                        self.keyword_to_category[keyword_lower] = []
                    
                    if category_lower not in self.keyword_to_category[keyword_lower]:
                        self.keyword_to_category[keyword_lower].append(category_lower)
                    
                    self.category_keywords[category_lower].append(keyword_lower)
        
        logger.debug(f"关键词索引构建完成: {len(self.keyword_to_category)} 个关键词映射")
    
    def _train_naive_bayes(self):
        self.nb_classifier = NaiveBayesClassifier(smoothing=1.0)
        
        training_docs = []
        training_labels = []
        
        for category, keywords in self.category_keywords.items():
            for keyword in keywords:
                doc = {
                    'words': self._tokenize_text(keyword * 10)
                }
                training_docs.append(doc)
                training_labels.append(category)
        
        if training_docs:
            self.nb_classifier.train(training_docs, training_labels)
    
    def _tokenize_text(self, text: str) -> List[str]:
        if not text:
            return []
        
        text_lower = text.lower()
        
        tokens = []
        
        i = 0
        while i < len(text_lower):
            char = text_lower[i]
            
            if '\u4e00' <= char <= '\u9fff':
                max_match = 1
                for word_len in range(2, min(6, len(text_lower) - i + 1)):
                    potential_word = text_lower[i:i+word_len]
                    if potential_word in self.keyword_to_category or potential_word in self.category_keywords:
                        max_match = word_len
                
                word = text_lower[i:i+max_match]
                if word not in self.stop_words and len(word.strip()) > 0:
                    tokens.append(word)
                i += max_match
            
            elif char.isalpha():
                j = i
                while j < len(text_lower) and text_lower[j].isalpha():
                    j += 1
                word = text_lower[i:j]
                if word not in self.stop_words and len(word) > 1:
                    tokens.append(word)
                i = j
            
            elif char.isdigit():
                j = i
                while j < len(text_lower) and (text_lower[j].isdigit() or text_lower[j] in ['.', ',', '-']):
                    j += 1
                i = j
            
            else:
                i += 1
        
        return tokens
    
    def classify_document(self, document: Dict) -> Tuple[str, List[str], Dict[str, float]]:
        try:
            title = document.get('title', '')
            file_path = document.get('file_path', '')
            
            content = document.get('content', '')
            if not content:
                content = self._read_document_content(file_path)
            
            full_text = f"{title} {content}"
            
            tokens = self._tokenize_text(full_text)
            
            keyword_matches = defaultdict(int)
            matched_keywords = []
            
            for token in tokens:
                if token in self.keyword_to_category:
                    categories = self.keyword_to_category[token]
                    for category in categories:
                        keyword_matches[category] += 2
                    if token not in matched_keywords:
                        matched_keywords.append(token)
            
            for category, keywords in self.category_keywords.items():
                for keyword in keywords:
                    if keyword in full_text.lower():
                        keyword_matches[category] += 3
            
            doc_for_nb = {'words': tokens}
            nb_predicted, nb_probabilities = self.nb_classifier.predict(doc_for_nb)
            
            combined_scores = {}
            max_keyword_score = max(keyword_matches.values()) if keyword_matches else 1
            
            for category in self.category_keywords.keys():
                keyword_score = keyword_matches.get(category, 0)
                keyword_normalized = keyword_score / max_keyword_score if max_keyword_score > 0 else 0
                
                nb_score = nb_probabilities.get(category, 0.01)
                
                if keyword_score > 0:
                    combined_scores[category] = keyword_normalized * 0.7 + nb_score * 0.3
                else:
                    combined_scores[category] = nb_score * 0.5
            
            if not combined_scores:
                return '未分类', [], {}
            
            primary_category = max(combined_scores, key=combined_scores.get)
            
            if combined_scores[primary_category] < 0.05:
                primary_category = '未分类'
            
            tags = []
            for token in tokens:
                if token in self.keyword_to_category and token not in tags:
                    tags.append(token)
                    if len(tags) >= 10:
                        break
            
            for category, score in sorted(combined_scores.items(), key=lambda x: x[1], reverse=True)[:3]:
                if category not in tags and category != '未分类':
                    tags.append(category)
                    if len(tags) >= 10:
                        break
            
            return primary_category, tags[:10], combined_scores
            
        except Exception as e:
            logger.error(f"分类文档失败: {str(e)}")
            return '未分类', [], {}
    
    def classify_documents(self, documents: List[Dict]) -> List[Dict]:
        classified_docs = []
        total = len(documents)
        
        for idx, doc in enumerate(documents, 1):
            category, tags, scores = self.classify_document(doc)
            doc_copy = doc.copy()
            doc_copy['category'] = category
            doc_copy['tags'] = tags
            doc_copy['classification_scores'] = scores
            classified_docs.append(doc_copy)
            
            if idx % 10 == 0 or idx == total:
                logger.debug(f"分类进度: {idx}/{total}")
        
        logger.info(f"文档分类完成: {len(classified_docs)} 个文档")
        return classified_docs
    
    def _read_document_content(self, file_path: str) -> str:
        if not file_path:
            return ""
        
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
    
    def get_categories(self) -> List[str]:
        return list(self.keyword_rules.keys())
    
    def get_keywords_for_category(self, category: str) -> List[str]:
        return self.keyword_rules.get(category, [])
    
    def add_category(self, category: str, keywords: List[str]):
        if category not in self.keyword_rules:
            self.keyword_rules[category] = []
        self.keyword_rules[category].extend(keywords)
        self._build_keyword_index()
        self._train_naive_bayes()
        logger.info(f"已添加分类: {category}")
    
    def remove_category(self, category: str):
        if category in self.keyword_rules:
            del self.keyword_rules[category]
            self._build_keyword_index()
            self._train_naive_bayes()
            logger.info(f"已移除分类: {category}")
    
    def update_category_keywords(self, category: str, keywords: List[str]):
        self.keyword_rules[category] = keywords
        self._build_keyword_index()
        self._train_naive_bayes()
        logger.info(f"已更新分类关键词: {category}")
    
    def save_config(self, config_path: str = None):
        if not HAS_YAML:
            raise ImportError("请安装PyYAML以支持保存配置文件: pip install pyyaml")
        
        save_path = config_path if config_path else self.config_path
        
        if not save_path:
            save_path = os.path.join(os.getcwd(), 'doc_indexer_config.yaml')
        
        config_dir = os.path.dirname(save_path)
        if config_dir and not os.path.exists(config_dir):
            os.makedirs(config_dir, exist_ok=True)
        
        config = {
            'categories': self.keyword_rules
        }
        
        with open(save_path, 'w', encoding='utf-8') as f:
            yaml.dump(config, f, allow_unicode=True, default_flow_style=False)
        
        logger.info(f"配置已保存到: {save_path}")
        return save_path
