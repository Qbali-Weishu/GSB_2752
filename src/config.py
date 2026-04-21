import os
from datetime import datetime

# 支持的文档文件扩展名
SUPPORTED_EXTENSIONS = ['.txt', '.md', '.doc', '.docx', '.pdf']

# 默认关键词分类规则
DEFAULT_KEYWORD_RULES = {
    '技术文档': [
        '技术', '开发', '代码', '编程', '算法', '数据结构', 'API', '接口',
        '数据库', '服务器', '网络', '安全', '测试', '部署', '运维', '架构',
        '前端', '后端', '移动端', '云计算', '大数据', '人工智能', '机器学习',
        '深度学习', '区块链', '物联网', '5G', '量子计算'
    ],
    '产品策划': [
        '产品', '需求', '功能', '用户', '体验', '交互', '界面', '原型',
        '设计', '迭代', '版本', '上线', '运营', '推广', '营销', '品牌',
        '市场', '竞品', '分析', '调研', '用户画像', '使用场景', '用户故事',
        '产品路线图', 'MVP', 'PMF', '增长黑客', 'A/B测试', '漏斗分析'
    ],
    '工作总结': [
        '总结', '汇报', '报告', '周报', '月报', '季报', '年报', '复盘',
        '回顾', '展望', '计划', '目标', '成果', '问题', '挑战', '解决方案',
        '经验', '教训', '改进', '优化', '提升', '效率', '质量', '团队',
        '协作', '沟通', '执行', '落地', '里程碑', '关键指标', 'KPI', 'OKR'
    ],
    '会议纪要': [
        '会议', '纪要', '记录', '议程', '议题', '讨论', '决议', '行动项',
        '参会人', '主持人', '时间', '地点', '待办', '跟进', '反馈', '结果',
        '评审', '审批', '确认', '共识', '分歧', '下一步', '截止日期',
        '责任人', '参与方', '相关方', '干系人', '决策', '结论'
    ],
    '营销文案': [
        '营销', '推广', '广告', '文案', '内容', '传播', '品牌', '产品',
        '促销', '活动', '节日', '热点', '话题', '流量', '转化', '用户',
        '粉丝', '社群', '运营', '内容营销', '社交媒体', '短视频', '直播',
        'KOL', 'KOC', '种草', '带货', '转化率', '点击率', '曝光量'
    ],
    '新闻稿': [
        '新闻', '稿', '发布', '宣布', '推出', '上线', '融资', '并购',
        '合作', '战略', '发布会', '媒体', '采访', '报道', '专访', '声明',
        '公告', '通知', '获奖', '荣誉', '里程碑', '突破', '创新',
        '行业', '市场', '趋势', '动态', '资讯', '要闻', '头条'
    ]
}

# 默认输出配置
DEFAULT_OUTPUT_CONFIG = {
    'index_file': '稿件索引表.csv',
    'stats_file': '产出统计报告.txt',
    'encoding': 'utf-8',
    'delimiter': ',',
    'quotechar': '"'
}

# 模拟文档生成配置
DEFAULT_GENERATOR_CONFIG = {
    'min_word_count': 300,
    'max_word_count': 2000,
    'default_categories': list(DEFAULT_KEYWORD_RULES.keys()),
    'date_range': {
        'start': datetime(2024, 1, 1),
        'end': datetime.now()
    }
}

def get_project_root():
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def get_config_path():
    return os.path.join(get_project_root(), 'config', 'custom_rules.yaml')

def ensure_dir_exists(directory):
    if not os.path.exists(directory):
        os.makedirs(directory, exist_ok=True)
