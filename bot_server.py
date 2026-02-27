"""
飞书群机器人 - 自动保存微信文章到多维表格
部署方式: Railway/Render/Vercel (免费额度足够个人使用)
"""

import os
import json
import re
import asyncio
import logging
from datetime import datetime
from typing import Optional, Dict, Any

import requests
from fastapi import FastAPI, Request, BackgroundTasks
from fastapi.responses import JSONResponse
from pydantic import BaseModel

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Feishu Article Bot")

# ========== 配置 ==========
# 从环境变量读取配置
FEISHU_APP_ID = os.getenv("FEISHU_APP_ID", "")
FEISHU_APP_SECRET = os.getenv("FEISHU_APP_SECRET", "")
FEISHU_BOT_WEBHOOK = os.getenv("FEISHU_BOT_WEBHOOK", "")  # 群机器人Webhook
BITABLE_APP_TOKEN = os.getenv("BITABLE_APP_TOKEN", "")
BITABLE_TABLE_ID = os.getenv("BITABLE_TABLE_ID", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")  # 可选，用于AI摘要

# ========== 飞书API封装 ==========
class FeishuAPI:
    def __init__(self, app_id: str, app_secret: str):
        self.app_id = app_id
        self.app_secret = app_secret
        self.tenant_access_token = None
        self.token_expire_time = 0

    def get_tenant_access_token(self) -> str:
        """获取飞书租户访问令牌"""
        if self.tenant_access_token and datetime.now().timestamp() < self.token_expire_time:
            return self.tenant_access_token

        url = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal"
        headers = {"Content-Type": "application/json"}
        data = {
            "app_id": self.app_id,
            "app_secret": self.app_secret
        }

        try:
            response = requests.post(url, headers=headers, json=data, timeout=10)
            result = response.json()

            if result.get("code") == 0:
                self.tenant_access_token = result["tenant_access_token"]
                self.token_expire_time = datetime.now().timestamp() + result["expire"] - 60
                return self.tenant_access_token
            else:
                logger.error(f"Failed to get token: {result}")
                return ""
        except Exception as e:
            logger.error(f"Error getting token: {e}")
            return ""

    def send_message(self, chat_id: str, text: str):
        """发送文本消息到群聊"""
        token = self.get_tenant_access_token()
        if not token:
            return False

        url = "https://open.feishu.cn/open-apis/im/v1/messages"
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
        params = {"receive_id_type": "chat_id"}
        data = {
            "receive_id": chat_id,
            "msg_type": "text",
            "content": json.dumps({"text": text})
        }

        try:
            response = requests.post(url, headers=headers, params=params, json=data, timeout=10)
            result = response.json()
            return result.get("code") == 0
        except Exception as e:
            logger.error(f"Error sending message: {e}")
            return False

    def add_record_to_bitable(self, fields: dict) -> bool:
        """添加记录到多维表格"""
        token = self.get_tenant_access_token()
        if not token:
            return False

        url = f"https://open.feishu.cn/open-apis/bitable/v1/apps/{BITABLE_APP_TOKEN}/tables/{BITABLE_TABLE_ID}/records"
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
        data = {"fields": fields}

        try:
            response = requests.post(url, headers=headers, json=data, timeout=10)
            result = response.json()

            if result.get("code") == 0:
                logger.info("Record added to Bitable successfully")
                return True
            else:
                logger.error(f"Failed to add record: {result}")
                return False
        except Exception as e:
            logger.error(f"Error adding record: {e}")
            return False


# ========== 微信文章提取 ==========
class WeChatArticleExtractor:
    """提取微信公众号文章内容"""

    @staticmethod
    def extract(url: str) -> Dict[str, str]:
        """提取文章信息"""
        logger.info(f"Extracting article from: {url}")

        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            }

            response = requests.get(url, headers=headers, timeout=15)
            response.encoding = 'utf-8'
            html = response.text

            # 提取标题
            title_match = re.search(r'<h1[^>]*class="rich_media_title[^"]*"[^>]*>(.*?)</h1>', html, re.DOTALL)
            title = title_match.group(1).strip() if title_match else "无标题"
            title = re.sub(r'<[^>]+>', '', title)  # 去除HTML标签

            # 提取作者（公众号名称）
            author_match = re.search(r'<a[^>]*id="js_name"[^>]*>(.*?)</a>', html, re.DOTALL)
            if not author_match:
                author_match = re.search(r'<span[^>]*class="profile_nickname"[^>]*>(.*?)</span>', html, re.DOTALL)
            author = author_match.group(1).strip() if author_match else "未知公众号"
            author = re.sub(r'<[^>]+>', '', author)

            # 提取发布时间
            time_match = re.search(r'<em[^>]*id="publish_time"[^>]*>(.*?)</em>', html)
            if not time_match:
                time_match = re.search(r'var s="(\d{4}-\d{2}-\d{2})"', html)
            publish_time = time_match.group(1).strip() if time_match else datetime.now().strftime("%Y-%m-%d")

            # 提取正文内容
            content_match = re.search(r'<div[^>]*id="js_content"[^>]*>(.*?)</div>\s*<script', html, re.DOTALL)
            if content_match:
                content = content_match.group(1)
                # 简单清理HTML标签
                content = re.sub(r'<[^>]+>', '', content)
                content = re.sub(r'\s+', ' ', content).strip()
            else:
                content = ""

            return {
                "title": title,
                "content": content[:3000],  # 限制长度
                "author": author,
                "publish_time": publish_time,
                "url": url
            }

        except Exception as e:
            logger.error(f"Error extracting article: {e}")
            return {
                "title": "提取失败",
                "content": str(e),
                "author": "未知",
                "publish_time": datetime.now().strftime("%Y-%m-%d"),
                "url": url
            }


# ========== AI处理 ==========
class ArticleProcessor:
    """文章AI处理：摘要和分类"""

    CATEGORIES = ["科技", "生活", "教育", "娱乐", "财经", "健康", "其他"]

    @classmethod
    def process(cls, title: str, content: str) -> Dict[str, str]:
        """生成摘要和分类"""
        # 生成简单摘要（取前200字）
        if len(content) > 200:
            # 尝试在句子边界截断
            sentences = re.split(r'[。！？.!?]', content[:300])
            summary = ""
            for s in sentences:
                if len(summary) + len(s) < 180:
                    summary += s + "。"
                else:
                    break
            if not summary:
                summary = content[:150] + "..."
        else:
            summary = content

        # 简单关键词分类
        text_lower = (title + " " + content[:500]).lower()
        category_scores = {}

        keywords_map = {
            "科技": ["ai", "人工智能", "技术", "科技", "编程", "软件", "硬件", "互联网", "数码", "算法"],
            "生活": ["美食", "旅行", "穿搭", "家居", "生活", "日常", "情感", "婚姻", "亲子"],
            "教育": ["教育", "学习", "考试", "培训", "知识", "大学", "学校", "课程", "考研"],
            "娱乐": ["电影", "电视剧", "综艺", "明星", "八卦", "娱乐", "音乐", "游戏", "小说"],
            "财经": ["股票", "基金", "投资", "理财", "财经", "经济", "商业", "创业", "金融", "赚钱"],
            "健康": ["健康", "医疗", "养生", "运动", "健身", "减肥", "心理", "疾病", "医院"]
        }

        for category, keywords in keywords_map.items():
            score = sum(1 for kw in keywords if kw in text_lower)
            if score > 0:
                category_scores[category] = score

        if category_scores:
            category = max(category_scores, key=category_scores.get)
        else:
            category = "其他"

        return {
            "summary": summary,
            "category": category
        }


# ========== 初始化 ==========
feishu_api = FeishuAPI(FEISHU_APP_ID, FEISHU_APP_SECRET)


# ========== API端点 ==========
@app.post("/webhook")
async def feishu_webhook(request: Request, background_tasks: BackgroundTasks):
    """
    飞书事件订阅 Webhook
    需要配置到飞书开放平台的事件订阅URL
    """
    body = await request.json()
    logger.info(f"Received webhook: {json.dumps(body, ensure_ascii=False)}")

    # URL验证（首次配置时需要）
    if body.get("type") == "url_verification":
        return {"challenge": body.get("challenge")}

    # 处理消息事件
    if "event" in body:
        event = body["event"]

        # 只处理群聊消息
        if event.get("message_type") == "group":
            message_content = event.get("content", "")
            chat_id = event.get("chat_id")
            sender = event.get("sender", {}).get("sender_id", {}).get("open_id", "unknown")

            # 尝试提取URL
            url_pattern = r'https?://mp\.weixin\.qq\.com/s/[a-zA-Z0-9_-]+'
            urls = re.findall(url_pattern, message_content)

            if urls:
                # 在后台处理，避免超时
                background_tasks.add_task(process_article, urls[0], chat_id, sender)
                return {"status": "processing"}

    return {"status": "ok"}


async def process_article(url: str, chat_id: str, sender: str):
    """后台处理文章"""
    try:
        # 1. 发送"处理中"消息
        feishu_api.send_message(chat_id, "🤖 正在提取文章内容...")

        # 2. 提取文章
        article = WeChatArticleExtractor.extract(url)

        # 3. AI处理
        feishu_api.send_message(chat_id, "🧠 正在生成摘要和分类...")
        ai_result = ArticleProcessor.process(article["title"], article["content"])

        # 4. 保存到多维表格
        feishu_api.send_message(chat_id, "💾 正在保存到多维表格...")

        fields = {
            "标题": article["title"],
            "摘要": ai_result["summary"],
            "分类": ai_result["category"],
            "链接": {"text": "查看原文", "link": url},
            "作者": article["author"],
            "发布时间": article["publish_time"],
            "保存时间": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        success = feishu_api.add_record_to_bitable(fields)

        # 5. 发送结果
        if success:
            message = f"✅ 保存成功！\n\n📄 {article['title']}\n🏷️ 分类：{ai_result['category']}\n📝 {ai_result['summary'][:100]}..."
        else:
            message = f"❌ 保存失败，请检查多维表格配置\n\n📄 {article['title']}"

        feishu_api.send_message(chat_id, message)

    except Exception as e:
        logger.error(f"Error processing article: {e}")
        feishu_api.send_message(chat_id, f"❌ 处理失败：{str(e)}")


@app.post("/bot-webhook")
async def bot_webhook(request: Request, background_tasks: BackgroundTasks):
    """
    群机器人 Webhook（更简单的方式）
    不需要配置事件订阅，直接添加群机器人即可
    """
    body = await request.json()
    logger.info(f"Received bot webhook: {json.dumps(body, ensure_ascii=False)}")

    # 获取消息内容
    text_content = body.get("text", "")
    chat_id = body.get("open_chat_id", "") or body.get("open_id", "")

    # 提取微信文章链接
    url_pattern = r'https?://mp\.weixin\.qq\.com/s/[a-zA-Z0-9_-]+'
    urls = re.findall(url_pattern, text_content)

    if urls:
        background_tasks.add_task(process_article_bot, urls[0], chat_id)
        return JSONResponse(content={"status": "processing"})

    return JSONResponse(content={"status": "no_url_found"})


async def process_article_bot(url: str, chat_id: str):
    """通过群机器人处理文章"""
    try:
        # 提取和处理文章
        article = WeChatArticleExtractor.extract(url)
        ai_result = ArticleProcessor.process(article["title"], article["content"])

        # 保存到表格
        fields = {
            "标题": article["title"],
            "摘要": ai_result["summary"],
            "分类": ai_result["category"],
            "链接": {"text": "查看原文", "link": url},
            "作者": article["author"],
            "发布时间": article["publish_time"],
            "保存时间": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        success = feishu_api.add_record_to_bitable(fields)

        # 通过Webhook回复
        if FEISHU_BOT_WEBHOOK:
            if success:
                reply = {
                    "msg_type": "text",
                    "content": {
                        "text": f"✅ 已保存到多维表格\n\n📄 {article['title']}\n🏷️ {ai_result['category']}"
                    }
                }
            else:
                reply = {
                    "msg_type": "text",
                    "content": {"text": "❌ 保存失败，请检查配置"}
                }

            requests.post(FEISHU_BOT_WEBHOOK, json=reply, timeout=10)

    except Exception as e:
        logger.error(f"Error: {e}")


@app.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "ok",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0"
    }


@app.get("/")
async def root():
    """首页"""
    return {
        "name": "飞书文章收集机器人",
        "version": "1.0.0",
        "endpoints": [
            "/webhook - 飞书事件订阅",
            "/bot-webhook - 群机器人Webhook",
            "/health - 健康检查"
        ]
    }


# ========== 本地测试 ==========
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)
