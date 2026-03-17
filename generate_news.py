#!/usr/bin/env python3
"""AI新闻简报生成器 - 界面新闻风格

生成流程：
1. 从RSS源获取最新热点新闻
2. 用GLM API筛选并浓缩标题
3. 生成界面新闻风格的图片
"""

from PIL import Image, ImageDraw, ImageFont
import os
import json
import feedparser
from datetime import datetime
import re
from urllib.request import urlopen, Request
import random

# 配置文件路径
CONFIG_PATH = os.path.join(os.path.dirname(__file__), 'config.json')

# 默认配置（如果config.json不存在）
DEFAULT_CONFIG = {
    "glm_api_key": "",
    "output_dir": "./output",
    "image_output_path": "./output/AI圈快讯_{date}.png"
}

def load_config():
    """加载配置文件"""
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    return DEFAULT_CONFIG

# RSS源配置
RSS_SOURCES = [
    {"name": "36氪", "url": "https://36kr.com/feed"},
    {"name": "虎嗅", "url": "https://www.huxiu.com/rss/0.xml"},
    {"name": "界面", "url": "https://www.jiemian.com/rss/news.xml"},
    {"name": "少数派", "url": "https://sspai.com/feed"},
    {"name": "量子位", "url": "https://www.qbitai.com/feed"},
    {"name": "机器之心", "url": "https://www.jiqizhixin.com/rss"},
    {"name": "钛媒体", "url": "https://www.tmtpost.com/feed"},
    {"name": "雷锋网", "url": "https://www.leiphone.com/feed"},
    {"name": "极客公园", "url": "https://www.geekpark.net/rss"},
    {"name": "InfoQ", "url": "https://www.infoq.cn/feed"},
    {"name": "TechCrunch", "url": "https://techcrunch.com/feed/"},
    {"name": "VentureBeat AI", "url": "https://venturebeat.com/ai/feed/"}
]

# 图片尺寸
WIDTH = 380
HEIGHT = 680

# 界面新闻风格配色
COLORS = {
    'bg': (255, 255, 255),
    'header_line': (220, 220, 220),
    'title': (26, 26, 26),
    'date': (153, 153, 153),
    'order_num_top3': (220, 53, 69),
    'order_num': (150, 150, 150),
    'order_line': (240, 240, 240),
    'news_text': (51, 51, 51),
}

# 俏皮话库
FOOTER_QUOTES = [
    # 原版
    "月亮不睡我不睡，我是秃头小宝贝",

    # 心灵鸡汤
    "今天也是元气满满的一天",
    "慢慢来，比较快",
    "种一棵树最好的时间是十年前，其次是现在",
    "你所做的事情，终将以某种方式回报你",
    "保持热爱，奔赴山海",
    "生活明朗，万物可爱",

    # 中国节日运营文案
    "新年快乐，龙年大吉",
    "元宵佳节，团团圆圆",
    "清明时节，踏青祭祖",
    "劳动最光荣，致敬奋斗者",
    "端午安康，粽叶飘香",
    "月圆人团圆，中秋佳节",
    "国庆快乐，盛世华诞",
    "岁岁重阳，今又重阳",
]


def get_font(size, bold=False):
    """获取字体"""
    fonts = [
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Light.ttc",
        "arial.ttf",
    ]
    for f in fonts:
        if os.path.exists(f):
            try:
                return ImageFont.truetype(f, size)
            except:
                pass
    return ImageFont.load_default()


def summarize_titles(titles, api_key):
    """用GLM API筛选AI相关新闻并浓缩为一句话简报"""
    if not titles:
        return []

    if not api_key:
        print("警告: 未配置GLM API密钥，使用默认新闻")
        return get_default_news()

    titles_text = "\n".join([f"{i+1}. {t}" for i, t in enumerate(titles[:25])])

    prompt = f"""任务：从新闻中只挑选AI相关的，改写成20字以内的信息完整简报。

只保留包含以下关键词的新闻：
AI、大模型、GPT、Claude、ChatGPT、Gemini、DeepSeek、Kimi、芯片、GPU、算力、机器人、自动驾驶、OpenAI、英伟达

排序规则（重要！）：
1. 国际大事件优先（OpenAI、谷歌、Meta、微软等）
2. 国内影响国际的大事件（如DeepSeek 2.0）
3. 国内重要新闻
4. 其他

改写示例：
- 华为发布AI数据基础设施 → 华为发布AI基建，算力提升3倍
- GDC中国游戏大厂展示AI肌肉 → GDC中国大厂展示AI游戏技术
- 首批场外双创AI指数基金获批 → 首批10家AI指数基金获批
- 马斯克用AI卖货，中国公司AI管理货架 → 马斯克AI带货日销破百万
- 滴滴AI打车升级 → 滴滴AI打车升级支持语音叫车

新闻列表：
{titles_text}

要求：
- 不是AI相关的直接跳过
- 20字以内，包含关键数字/时间/地点
- 按重要性排序输出
- 输出格式：1.简报 2.简报

请输出："""

    payload = {
        "model": "glm-4-flash",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.2,
        "max_tokens": 2000
    }

    try:
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        }
        req = Request("https://open.bigmodel.cn/api/paas/v4/chat/completions",
                      data=json.dumps(payload).encode('utf-8'),
                      headers=headers)
        resp = urlopen(req, timeout=30)
        result = json.loads(resp.read().decode('utf-8'))
        text = result['choices'][0]['message']['content']

        # 解析返回的标题
        summarized = []
        for line in text.strip().split('\n'):
            # 去掉序号和"简报："等前缀
            line = re.sub(r'^(简报：|标题[\d]+：|[\d]+\.\s*|[\d]+、)', '', line.strip())
            # 去除特殊符号但保留中文标点
            line = re.sub(r'[「」『』《》、\[\]（）()｜]', '', line).strip()

            # 过滤掉说明性文字
            skip_words = ['以下', '筛选', '格式', '示例', '输出', '必须', '尽量', '保留', '删除', '标题', '简报', '任务']
            if (line and len(line) >= 8 and len(line) <= 35 and
                not any(w in line for w in skip_words)):

                # 超过20字时，尝试在逗号处截断
                if len(line) > 20:
                    line = line[:20]
                    if '，' in line:
                        line = line[:line.rindex('，')]
                summarized.append(line.strip())

        # 去重
        seen = set()
        unique_summarized = []
        for s in summarized:
            if s not in seen:
                seen.add(s)
                unique_summarized.append(s)

        if len(unique_summarized) >= 3:
            # 不足10条时，用默认AI新闻补充
            if len(unique_summarized) < 10:
                default_news = get_default_news()
                unique_summarized += default_news[:10 - len(unique_summarized)]
            return unique_summarized[:10]
        else:
            # 太少了，用默认AI新闻
            return get_default_news()

    except Exception as e:
        print(f"GLM API调用失败: {e}")
        return [t[:20] for t in titles[:10]]


def fetch_news_from_rss(api_key):
    """从RSS源获取最新热点新闻"""
    all_news = []
    seen_titles = set()

    for source in RSS_SOURCES:
        try:
            print(f"正在获取 {source['name']}...")
            feed = feedparser.parse(source['url'])

            for entry in feed.entries[:25]:  # 每个源取前25条，以便AI筛选
                title = entry.get('title', '').strip()
                # 去重
                if title and title not in seen_titles:
                    seen_titles.add(title)
                    all_news.append(title)

            # 打印AI相关源的示例标题
            if source['name'] in ['量子位', '机器之心']:
                ai_samples = [t for t in all_news[-5:] if any(kw in t for kw in ['AI', 'GPT', '模型', '芯片', '智能'])]
                if ai_samples:
                    print(f"  → {source['name']} AI相关: {ai_samples[0][:30]}...")

        except Exception as e:
            print(f"获取 {source['name']} 失败: {e}")
            continue

    if len(all_news) >= 20:
        print(f"\n正在筛选AI相关并浓缩...")
        result = summarize_titles(all_news, api_key)
        if len(result) < 1:
            print("AI筛选结果为空，使用默认AI新闻")
            return get_default_news()
        return result
    else:
        print(f"仅获取到 {len(all_news)} 条新闻，使用默认AI新闻")
        return get_default_news()


def get_default_news():
    """默认AI新闻列表（API失败时使用）"""
    return [
        "OpenAI将发布GPT-5，性能大幅提升",
        "Kimi估值飙升至1200亿，月活破千万",
        "OpenAI投6000亿建算力中心",
        "网信办要求AI生成内容必须标识",
        "Claude 4发布，推理能力超越人类",
        "字节跳动推出AI模型豆包",
        "谷歌Gemini 2.0支持百万token上下文",
        "ChatGPT广告业务仅限美国地区",
        "Meta AI引发失业潮担忧，多行业受冲击",
        "AI芯片需求激增，英伟达供不应求",
    ]


def get_seasonal_footer():
    """根据日期获取节日/季节文案"""
    now = datetime.now()
    month = now.month
    day = now.day

    # 春节（大致日期）
    if (month == 1 and day >= 25) or (month == 2 and day <= 15):
        return "新年快乐，龙年大吉"
    # 元宵节
    if month == 2 and 15 <= day <= 20:
        return "元宵佳节，团团圆圆"
    # 清明节
    if month == 4 and 3 <= day <= 7:
        return "清明时节，踏青祭祖"
    # 劳动节
    if month == 5 and 1 <= day <= 3:
        return "劳动最光荣，致敬奋斗者"
    # 端午节
    if month == 6 and 8 <= day <= 12:
        return "端午安康，粽叶飘香"
    # 中秋节
    if month == 9 and 15 <= day <= 22:
        return "月圆人团圆，中秋佳节"
    # 国庆节
    if month == 10 and 1 <= day <= 7:
        return "国庆快乐，盛世华诞"
    # 重阳节
    if month == 10 and 20 <= day <= 26:
        return "岁岁重阳，今又重阳"

    return None  # 没有特殊节日


def generate_news_image(news_list=None, output_path=None, footer_text=None):
    """生成新闻简报图片"""
    config = load_config()

    if news_list is None:
        news_list = get_default_news()

    # 确保输出目录存在
    output_dir = config.get('output_dir', './output')
    os.makedirs(output_dir, exist_ok=True)

    if output_path is None:
        date_str = datetime.now().strftime("%Y%m%d")
        output_path = os.path.join(output_dir, f'AI圈快讯_{date_str}.png')

    if footer_text is None:
        footer_text = random.choice(FOOTER_QUOTES)

    img = Image.new('RGB', (WIDTH, HEIGHT), COLORS['bg'])
    draw = ImageDraw.Draw(img)

    # 字体
    title_font = get_font(28)
    date_font = get_font(16)
    order_font = get_font(18)
    news_font = get_font(18)

    # === 顶部标题区域 ===
    header_y = 40

    # 左侧红色竖线
    draw.line([(30, header_y), (30, header_y + 30)], fill=COLORS['order_num_top3'], width=3)

    # 主标题
    draw.text((45, header_y + 5), "热门排行", fill=COLORS['title'], font=title_font, anchor="lm")

    # 日期
    date_str = datetime.now().strftime("%B %d")  # March 17
    draw.text((WIDTH - 30, header_y + 10), date_str, fill=COLORS['date'], font=date_font, anchor="rm")

    # 分隔线
    draw.line([(30, header_y + 45), (WIDTH - 30, header_y + 45)], fill=COLORS['header_line'], width=1)

    # === 新闻列表 ===
    y_start = header_y + 70
    line_height = 52

    # 获取文字高度
    text_bbox = news_font.getbbox("测试")
    text_height = text_bbox[3] - text_bbox[1]
    line_inner_padding = (line_height - text_height) / 2

    for i, news_text in enumerate(news_list, 1):
        y = y_start + (i - 1) * line_height + line_inner_padding

        # 排名数字（基线对齐）
        order_color = COLORS['order_num_top3'] if i <= 3 else COLORS['order_num']
        draw.text((30, y), str(i), fill=order_color, font=order_font, anchor="ls")

        # 获取数字宽度
        num_bbox = order_font.getbbox(str(i))
        num_width = num_bbox[2] - num_bbox[0]

        # 新闻文字
        text_x = 30 + num_width + 8
        draw.text((text_x, y), news_text, fill=COLORS['news_text'], font=news_font, anchor="ls")

    # === 底部 ===
    footer_y = HEIGHT - 40
    footer_font = get_font(14)
    # 手动计算居中位置
    text_bbox = footer_font.getbbox(footer_text)
    text_width = text_bbox[2] - text_bbox[0]
    footer_x = (WIDTH - text_width) // 2
    draw.text((footer_x, footer_y), footer_text,
              fill=COLORS['date'], font=footer_font, anchor="ls")

    img.save(output_path)
    return output_path


if __name__ == '__main__':
    config = load_config()

    print("正在从RSS获取最新热点新闻...")
    news = fetch_news_from_rss(config.get('glm_api_key', ''))

    # 选择底部标语：优先节日文案，否则随机
    footer = get_seasonal_footer()
    if footer:
        print(f"\n📅 节日模式: {footer}")
    else:
        footer = random.choice(FOOTER_QUOTES)
        print(f"\n💬 底部标语: {footer}")

    print("\n正在生成新闻简报...")
    output_path = generate_news_image(news, footer_text=footer)
    print(f"✓ 生成完成: {output_path}")
    print(f"\n今日AI圈快讯：")
    for i, title in enumerate(news, 1):
        print(f"  {i}. {title}")
