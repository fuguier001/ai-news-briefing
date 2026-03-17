#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI新闻简报 - 邮件发送
每天自动发送AI圈快报到邮箱
"""

import sys
import os
import smtplib
import json
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from email.utils import formataddr

# 配置文件路径
CONFIG_PATH = os.path.join(os.path.dirname(__file__), 'config.json')


def load_config():
    """加载配置文件"""
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    print("❌ 错误: 配置文件不存在，请先复制 config.example.json 为 config.json 并填写配置")
    sys.exit(1)


def send_email_with_image(image_path, news_list, config):
    """发送带图片的邮件"""
    email_config = config.get('email', {})

    required_fields = ['smtp_server', 'smtp_port', 'sender_email', 'auth_code', 'recipient_email']
    for field in required_fields:
        if not email_config.get(field):
            print(f"❌ 错误: 配置中缺少 {field}")
            return False

    try:
        # 创建邮件
        msg = MIMEMultipart('related')
        msg['From'] = formataddr((email_config.get('sender_name', 'AI圈快讯'), email_config['sender_email']))
        msg['To'] = email_config['recipient_email']

        # 根据时间选择主题
        hour = datetime.now().hour
        if hour < 12:
            time_tag = "早报"
        else:
            time_tag = "晚报"

        msg['Subject'] = f"🤖 AI圈{time_tag} - {datetime.now().strftime('%Y-%m-%d')}"

        # HTML内容
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <style>
                body {{
                    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
                    line-height: 1.6;
                    color: #333;
                    background-color: #f5f5f5;
                    padding: 20px;
                }}
                .container {{
                    max-width: 500px;
                    margin: 0 auto;
                    background: white;
                    border-radius: 10px;
                    padding: 20px;
                    box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                }}
                h1 {{
                    color: #2c3e50;
                    border-bottom: 2px solid #e74c3c;
                    padding-bottom: 10px;
                    font-size: 24px;
                }}
                .news-item {{
                    padding: 10px 0;
                    border-bottom: 1px solid #ecf0f1;
                }}
                .news-item:last-child {{
                    border-bottom: none;
                }}
                .news-num {{
                    color: #e74c3c;
                    font-weight: bold;
                    display: inline-block;
                    width: 25px;
                }}
                .news-text {{
                    color: #333;
                }}
                .footer {{
                    color: #7f8c8d;
                    font-size: 12px;
                    text-align: center;
                    margin-top: 20px;
                    border-top: 1px solid #ecf0f1;
                    padding-top: 15px;
                }}
                .image-container {{
                    text-align: center;
                    margin: 20px 0;
                }}
                .image-container img {{
                    max-width: 100%;
                    border-radius: 8px;
                    box-shadow: 0 2px 8px rgba(0,0,0,0.1);
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>🤖 AI圈{time_tag}</h1>
                <p style="color: #7f8c8d; font-size: 14px;">
                    {datetime.now().strftime('%Y年%m月%d日')} | AI新闻简报自动生成
                </p>
        """

        # 新闻列表
        html += '<div class="news-list">'
        for i, news in enumerate(news_list, 1):
            html += f"""
                <div class="news-item">
                    <span class="news-num">{i}.</span>
                    <span class="news-text">{news}</span>
                </div>
            """
        html += '</div>'

        # 图片
        html += f"""
                <div class="image-container">
                    <img src="cid:news_image" alt="AI圈快讯">
                </div>
            """

        html += f"""
                <div class="footer">
                    <p>🤖 AI新闻简报自动生成 | 数据来源：各大科技媒体</p>
                    <p>📧 如有疑问，请回复本邮件</p>
                </div>
            </div>
        </body>
        </html>
        """

        # 添加HTML内容
        msg.attach(MIMEText(html, 'html', 'utf-8'))

        # 添加图片
        with open(image_path, 'rb') as f:
            img = MIMEApplication(f.read())
            img.add_header('Content-ID', '<news_image>')
            img.add_header('Content-Disposition', 'inline', filename=os.path.basename(image_path))
            msg.attach(img)

        # 连接SMTP服务器
        server = smtplib.SMTP(email_config['smtp_server'], email_config['smtp_port'])
        server.starttls()
        server.login(email_config['sender_email'], email_config['auth_code'])
        server.sendmail(email_config['sender_email'], [email_config['recipient_email']], msg.as_string())
        server.quit()

        return True

    except smtplib.SMTPAuthenticationError:
        print("❌ 认证失败: 授权码可能错误")
        return False
    except Exception as e:
        print(f"❌ 发送失败: {e}")
        return False


def main():
    """主函数"""
    config = load_config()

    # 导入生成器
    from generate_news import fetch_news_from_rss, generate_news_image

    print("🤖 AI圈快讯 - 邮件版")
    print(f"📅 时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()

    # 获取新闻
    print("📰 正在获取AI新闻...")
    news = fetch_news_from_rss(config.get('glm_api_key', ''))

    if not news:
        print("❌ 没有获取到新闻")
        return

    print(f"✓ 获取到 {len(news)} 条AI新闻")

    # 生成图片
    print("🖼️ 正在生成图片...")
    image_path = generate_news_image(news)
    print(f"✓ 图片生成完成: {image_path}")

    # 发送邮件
    email_config = config.get('email', {})
    print("📧 正在发送邮件到", email_config.get('recipient_email'))
    if send_email_with_image(image_path, news, config):
        print("✅ 邮件发送成功!")
    else:
        print("❌ 邮件发送失败")


if __name__ == '__main__':
    main()
