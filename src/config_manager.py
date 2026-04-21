import os
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
from pathlib import Path

try:
    import yaml
    HAS_YAML = True
except ImportError:
    HAS_YAML = False

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('doc_indexer')


class ConfigurationManager:
    DEFAULT_CONFIG = {
        'supported_extensions': ['.txt', '.md', '.doc', '.docx', '.pdf'],
        'categories': {
            '技术文档': [
                '微服务', 'RESTful', 'API网关', 'Redis', 'Kafka', 'Docker', 'Kubernetes',
                'Prometheus', 'Grafana', 'ELK', 'JWT', 'RBAC', 'Git', 'Git Flow', 'Jenkins',
                'Pull Request', 'JMeter', '主从复制', '读写分离', '缓存层', '消息队列',
                '负载均衡', '限流控制', '容器化', '弹性伸缩', '监控系统', '日志管理',
                '安全认证', '权限控制', '版本控制', '持续集成', '代码审查', '单元测试',
                '集成测试', '端到端测试', '性能测试', '安全测试', '漏洞扫描', '渗透测试',
                '数据备份', '增量备份', '全量备份', '灾备方案', '跨区域同步', '语义化版本',
                '架构设计', '部署手册', '技术方案', '系统架构', '数据库', '服务器',
                '网络安全', '云计算', '大数据', '人工智能', '机器学习', '深度学习',
                '区块链', '物联网', '5G', '量子计算', '算法', '数据结构', '前端',
                '后端', '移动端', '测试', '部署', '运维'
            ],
            '产品策划': [
                '用户画像', '用户旅程', 'MVP', 'roadmap', 'KANO模型', '用户故事', 'Figma',
                '尼尔森', 'A/B测试', '用户调研', '竞品分析', '市场定位', '差异化',
                '商业模式', '增长策略', '拉新', '激活', '留存', '变现', '推荐',
                '漏斗分析', 'DAU', 'MAU', '留存率', '转化率', '产品生命周期', '敏捷开发',
                'Sprint', '需求池', 'Jira', '需求优先级', '原型设计', '交互设计',
                '视觉设计', '扁平化', '品牌调性', '数据驱动', '定性访谈', '定量问卷',
                '功能对比', '体验评估', '价格策略', '变现途径', '关键指标', '导入期',
                '衰退期', '需求调研', '功能迭代', '用户需求', '使用场景', '产品路线图',
                'PMF', '增长黑客', '产品', '需求', '功能', '用户', '体验', '交互',
                '界面', '原型', '设计', '迭代', '版本', '上线', '运营', '推广',
                '营销', '品牌', '市场', '竞品', '分析', '调研'
            ],
            '工作总结': [
                '按时交付', '验收', '敏捷开发', '流程优化', '系统设计', '需求变更',
                '需求调研', '持续学习', '技术深度', '技术广度', '技术分享', '知识交流',
                '代码审查', '交付质量', '自动化工具', '重复劳动', '风险预警',
                '客户满意度', '生产问题', '平均响应时间', '审批流程', '审批效率',
                '技术文档', '最佳实践', '新人上手', '微服务架构', '性能提升',
                '资源优化', '成本下降', 'KPI完成率', '超额完成', '跨部门沟通',
                '项目风险管理', '高级工程师认证', '晋升答辩', '指导新人', '独立承担',
                '项目交付', '团队协作', '个人技能', '资源冲突', '有效沟通', '经验教训',
                '未来规划', '团队建设', '质量管理', '效率提升', '风险管控', '问题处理',
                '流程优化', '知识传承', '创新尝试', '成本控制', '目标达成', '改进方向',
                '职业发展', '团队贡献'
            ],
            '会议纪要': [
                '参会人员', '产品部', '技术部', '运营部', '市场部', '会议主题',
                '产品规划', '讨论会', '会议时间', '会议地点', '会议室', '会议主持',
                '会议记录', '行政部', '议题', '复盘总结', '目标制定', '用户增长',
                '营收增长', '资源调配', '开发人员', '运营支持', '风险评估',
                '市场竞争', '技术债务', '行动计划', '行动项', '详细计划', '技术方案',
                '运营方案', '待跟进事项', '截止日期', '下次会议', '决议记录',
                '讨论要点', '定价策略', '分歧', '调研', '参会人员确认', '无异议',
                '附件', '数据报表', '竞品分析报告', '抄送', '公司高管', '部门负责人',
                '存档', '档案柜', '保密级别', '内部公开', '版本号', '会议', '纪要',
                '记录', '议程', '议题', '讨论', '决议', '行动项', '参会人', '主持人',
                '时间', '地点', '待办', '跟进', '反馈', '结果', '评审', '审批',
                '确认', '共识', '下一步', '责任人', '参与方', '相关方', '干系人',
                '决策', '结论'
            ],
            '营销文案': [
                '限时特惠', '低至5折', '满减', '机会难得', '不容错过', '新品上市',
                '最新科技', '革命性体验', '首发优惠', '会员专享', '积分翻倍',
                '专属折扣', '优先发货', '尊享特权', '节日大促', '双11狂欢',
                '全年最低价', '提前加购', '锁定优惠', '限时秒杀', '爆款商品',
                '数量有限', '先到先得', '邀请有礼', '好友注册', '优惠券', '好评返现',
                '晒图评价', '现金返现', '组合优惠', '立省', '搭配购买', '订阅优惠',
                '自动发货', '免运费', '新人福利', '大礼包', '首单立减', '品牌日',
                '换季清仓', '售完即止', '拼团特惠', '成团立享', '直播间专属',
                '关注直播间', '限量赠品', '预售优惠', '支付定金', '尾款立减',
                '满赠活动', '精美礼品', '免息分期', '信用卡分期', '以旧换新',
                '旧机抵扣', '环保又省钱', '企业团购', '团购价', '生日特权',
                '生日当月', '生日专属礼品', '营销', '推广', '广告', '文案', '内容',
                '传播', '品牌', '产品', '促销', '活动', '节日', '热点', '话题',
                '流量', '转化', '用户', '粉丝', '社群', '运营', '内容营销', '社交媒体',
                '短视频', '直播', 'KOL', 'KOC', '种草', '带货', '点击率', '曝光量'
            ],
            '新闻稿': [
                'C轮融资', '投资机构', '领投', '融资金额', '新品发布会', '隆重举行',
                '嘉宾', '媒体记者', '战略合作', '行业巨头', '打造生态', '产业升级',
                '年度最佳创新企业', '持续创新', '高度认可', 'CEO', '公开信',
                '发展战略', '以客户为中心', '科创板', '股票代码', '首日涨幅',
                '品牌标识', '发展阶段', '全球扩张', '海外分公司', '新加坡', '硅谷',
                '社会责任报告', '环境保护', '员工关怀', '社区贡献', '年度业绩公告',
                '营收同比增长', '净利润同比增长', '超出市场预期', '技术突破',
                '自主研发', '核心技术', '国际专利', '行业领先', '人才战略',
                '行业顶尖专家', '世界级研发团队', '客户案例', '知名企业', '解决方案',
                '效率提升', '成本下降', '行业峰会', '主办方', '汇聚精英', '共话未来',
                '公益行动', '贫困地区', '物资捐赠', '教育资源', '合规认证', 'ISO9001',
                'ISO27001', '国际认证', '数据中心', '超大规模', '算力提升', '生态合作',
                '开发者生态', '赋能行业创新', '产品迭代', '核心产品', '全新体验',
                '性能提升', '媒体报道', '央视', '新闻联播', '创新成果', '行业引领',
                '新闻', '稿', '发布', '宣布', '推出', '上线', '融资', '并购',
                '合作', '战略', '发布会', '媒体', '采访', '报道', '专访', '声明',
                '公告', '通知', '获奖', '荣誉', '里程碑', '突破', '创新', '行业',
                '市场', '趋势', '动态', '资讯', '要闻', '头条'
            ]
        },
        'output': {
            'index_file': '稿件索引表.csv',
            'stats_file': '产出统计报告.txt',
            'encoding': 'utf-8',
            'delimiter': ',',
            'quotechar': '"'
        },
        'generator': {
            'min_word_count': 300,
            'max_word_count': 2000,
            'date_range': {
                'start': '2024-01-01',
                'end': None
            }
        },
        'stop_words': [
            '的', '了', '是', '在', '和', '与', '或', '这', '那', '有', '为',
            '以', '于', '上', '下', '中', '个', '及', '等', '并', '其', '他',
            '她', '它', '们', '这个', '那个', '这些', '那些', '可以', '能够',
            '需要', '应该', '必须', '可能', '会', '要', '就', '才', '也', '都',
            '还', '又', '再', '很', '更', '最', '太', '非常', '特别', '比较',
            '提升', '提高', '增加', '减少', '改善', '优化', '改进', '完善',
            '效率', '效果', '效益', '成果', '结果', '团队', '组织', '企业',
            '公司', '机构', '部门', '项目', '产品', '服务', '客户', '用户',
            '问题', '挑战', '目标', '任务', '工作', '事情', '情况', '状态',
            '重要', '关键', '主要', '核心'
        ]
    }

    def __init__(self, config_path: Optional[str] = None):
        self.config_path = config_path
        self.config = self._load_config()
        self._validate_config()

    def _load_config(self) -> Dict[str, Any]:
        config = self.DEFAULT_CONFIG.copy()
        
        if self.config_path:
            loaded_config = self._load_from_file(self.config_path)
            config = self._merge_config(config, loaded_config)
        else:
            default_paths = [
                os.path.join(os.getcwd(), 'doc_indexer_config.yaml'),
                os.path.join(os.getcwd(), 'doc_indexer_config.yml'),
                os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'config', 'custom_rules.yaml'),
            ]
            
            for path in default_paths:
                if os.path.exists(path):
                    logger.info(f"找到配置文件: {path}")
                    loaded_config = self._load_from_file(path)
                    config = self._merge_config(config, loaded_config)
                    self.config_path = path
                    break
        
        return config

    def _load_from_file(self, path: str) -> Dict[str, Any]:
        if not os.path.exists(path):
            return {}
        
        try:
            ext = os.path.splitext(path)[1].lower()
            
            if ext in ['.yaml', '.yml']:
                if not HAS_YAML:
                    logger.warning(f"未安装PyYAML，无法加载YAML配置文件: {path}")
                    return {}
                
                with open(path, 'r', encoding='utf-8') as f:
                    return yaml.safe_load(f) or {}
            
            elif ext == '.json':
                with open(path, 'r', encoding='utf-8') as f:
                    return json.load(f) or {}
            
            else:
                logger.warning(f"不支持的配置文件格式: {path}")
                return {}
                
        except Exception as e:
            logger.error(f"加载配置文件失败 {path}: {str(e)}")
            return {}

    def _merge_config(self, base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
        result = base.copy()
        
        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._merge_config(result[key], value)
            else:
                result[key] = value
        
        return result

    def _validate_config(self):
        try:
            if 'categories' not in self.config or not isinstance(self.config['categories'], dict):
                raise ValueError("配置文件必须包含 'categories' 字典")
            
            for category, keywords in self.config['categories'].items():
                if not isinstance(keywords, list):
                    logger.warning(f"分类 '{category}' 的关键词不是列表，已跳过")
                    continue
                
                if len(keywords) == 0:
                    logger.warning(f"分类 '{category}' 的关键词列表为空")
        
        except Exception as e:
            logger.error(f"配置验证失败: {str(e)}")
            raise

    def get(self, key: str, default: Any = None) -> Any:
        keys = key.split('.')
        value = self.config
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value

    def get_categories(self) -> Dict[str, List[str]]:
        return self.config.get('categories', {})

    def get_keywords(self, category: str) -> List[str]:
        return self.config.get('categories', {}).get(category, [])

    def get_supported_extensions(self) -> List[str]:
        return self.config.get('supported_extensions', [])

    def get_stop_words(self) -> set:
        return set(self.config.get('stop_words', []))

    def save(self, path: Optional[str] = None) -> str:
        save_path = path or self.config_path
        
        if not save_path:
            save_path = os.path.join(os.getcwd(), 'doc_indexer_config.yaml')
        
        try:
            dir_path = os.path.dirname(save_path)
            if dir_path and not os.path.exists(dir_path):
                os.makedirs(dir_path, exist_ok=True)
            
            ext = os.path.splitext(save_path)[1].lower()
            
            if ext in ['.yaml', '.yml']:
                if not HAS_YAML:
                    raise ImportError("请安装PyYAML以支持保存YAML配置文件: pip install pyyaml")
                
                with open(save_path, 'w', encoding='utf-8') as f:
                    yaml.dump(self.config, f, allow_unicode=True, default_flow_style=False, sort_keys=False)
            
            elif ext == '.json':
                with open(save_path, 'w', encoding='utf-8') as f:
                    json.dump(self.config, f, ensure_ascii=False, indent=2)
            
            else:
                raise ValueError(f"不支持的配置文件格式: {ext}")
            
            logger.info(f"配置已保存到: {save_path}")
            return save_path
            
        except Exception as e:
            logger.error(f"保存配置文件失败: {str(e)}")
            raise

    def save_config(self, path: Optional[str] = None) -> str:
        return self.save(path)

    def add_category(self, category: str, keywords: List[str]):
        if 'categories' not in self.config:
            self.config['categories'] = {}
        
        if category not in self.config['categories']:
            self.config['categories'][category] = []
        
        self.config['categories'][category].extend(keywords)
        self.config['categories'][category] = list(set(self.config['categories'][category]))
        logger.info(f"已添加分类: {category} (共 {len(self.config['categories'][category])} 个关键词)")

    def remove_category(self, category: str):
        if 'categories' in self.config and category in self.config['categories']:
            del self.config['categories'][category]
            logger.info(f"已移除分类: {category}")

    def add_keyword(self, category: str, keyword: str):
        if 'categories' not in self.config:
            self.config['categories'] = {}
        
        if category not in self.config['categories']:
            self.config['categories'][category] = []
        
        if keyword not in self.config['categories'][category]:
            self.config['categories'][category].append(keyword)
            logger.info(f"已添加关键词 '{keyword}' 到分类 '{category}'")

    def remove_keyword(self, category: str, keyword: str):
        if 'categories' in self.config and category in self.config['categories']:
            if keyword in self.config['categories'][category]:
                self.config['categories'][category].remove(keyword)
                logger.info(f"已从分类 '{category}' 移除关键词 '{keyword}'")


_config_instance = None

def get_config(config_path: Optional[str] = None) -> ConfigurationManager:
    global _config_instance
    if _config_instance is None or config_path is not None:
        _config_instance = ConfigurationManager(config_path)
    return _config_instance

def get_logger(name: str = 'doc_indexer') -> logging.Logger:
    return logging.getLogger(name)
