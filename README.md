# AI圈快讯自动化

每天早晚自动获取AI行业新闻，筛选浓缩后发送到邮箱。

## 功能

- 📰 从12个RSS源获取最新科技新闻
- 🤖 用GLM-4筛选AI相关内容
- ✍️ 浓缩成20字一句话简报
- 🖼️ 生成380×680精美图片
- 📧 每天早晚7点自动发邮件

## 效果预览

生成的图片采用界面新闻风格，包含：
- 顶部标题区域（红色竖线 + 日期）
- 10条AI简报（前3条红色序号）
- 底部随机俏皮话/节日文案

## 安装

### 1. 克隆项目

```bash
git clone https://github.com/yourusername/ai-news-briefing.git
cd ai-news-briefing
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置

复制配置模板并填写信息：

```bash
cp config.example.json config.json
```

编辑 `config.json`：
- `glm_api_key`: 智谱AI API密钥（[获取地址](https://open.bigmodel.cn/)）
- `email.smtp_*`: QQ邮箱配置
- `email.auth_code`: QQ邮箱授权码（邮箱设置 → 账户 → SMTP授权码）

### 4. 测试运行

```bash
python generate_news.py
```

检查 `output/` 目录生成的图片。

## 定时任务

### 方法一：crontab

```bash
crontab -e
```

添加：
```
0 7 * * * cd /path/to/ai-news-briefing && python send_email.py
0 19 * * * cd /path/to/ai-news-briefing && python send_email.py
```

### 方法二：OpenClaw

```bash
openclaw cron create \
  --name "AI圈早报" \
  --schedule "0 7 * * *" \
  --command "python /path/to/ai-news-briefing/send_email.py"
```

## 项目结构

```
ai-news-briefing/
├── generate_news.py      # 新闻抓取+图片生成
├── send_email.py         # 邮件发送
├── config.example.json   # 配置模板
├── requirements.txt      # 依赖
├── README.md             # 说明
└── output/               # 输出目录
```

## 技术栈

- **RSS解析**: feedparser
- **AI筛选**: 智谱GLM-4 Flash
- **图片生成**: PIL
- **邮件发送**: smtplib

## 配置说明

### GLM API密钥

1. 访问 [智谱AI开放平台](https://open.bigmodel.cn/)
2. 注册/登录
3. 获取API密钥

### QQ邮箱授权码

1. 登录QQ邮箱网页版
2. 设置 → 账户
3. 开启SMTP服务
4. 生成授权码

## 运行数据

- 每天抓取：200-300条原始新闻
- 筛选后：10-15条AI简报
- 准确率：约80%
- 运行成本：近乎零（GLM Flash免费）

## License

MIT
