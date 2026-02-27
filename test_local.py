"""
本地测试脚本
部署前先在本地测试机器人功能是否正常
"""

import os
import sys

# 设置测试环境变量
os.environ["FEISHU_BOT_WEBHOOK"] = "https://open.feishu.cn/open-apis/bot/v2/hook/test"
os.environ["BITABLE_APP_TOKEN"] = "test_token"
os.environ["BITABLE_TABLE_ID"] = "test_table"

from bot_server import WeChatArticleExtractor, ArticleProcessor

def test_extract_article():
    """测试文章提取"""
    print("=" * 50)
    print("测试1：微信文章提取")
    print("=" * 50)

    # 使用一个示例URL（可以替换为真实URL）
    test_url = "https://mp.weixin.qq.com/s/test-article-123"

    article = WeChatArticleExtractor.extract(test_url)

    print(f"标题：{article['title']}")
    print(f"作者：{article['author']}")
    print(f"发布时间：{article['publish_time']}")
    print(f"内容长度：{len(article['content'])} 字符")
    print(f"URL：{article['url']}")
    print("\n✅ 文章提取测试完成\n")


def test_ai_processing():
    """测试AI处理"""
    print("=" * 50)
    print("测试2：AI摘要和分类")
    print("=" * 50)

    title = "人工智能在医疗领域的最新突破"
    content = """
    近年来，人工智能技术在各个领域都取得了显著进展。在医疗领域，
    AI辅助诊断系统已经能够帮助医生识别肿瘤、分析病理切片。
    最新的研究表明，深度学习算法在肺癌早期筛查中的准确率已经超过95%。
    此外，AI还在药物研发、个性化治疗方案制定等方面展现出巨大潜力。
    未来，随着技术的不断进步，AI将在医疗健康领域发挥更加重要的作用。
    """

    result = ArticleProcessor.process(title, content)

    print(f"标题：{title}")
    print(f"分类：{result['category']}")
    print(f"摘要：{result['summary']}")
    print("\n✅ AI处理测试完成\n")


def test_health_endpoint():
    """测试健康检查端点"""
    print("=" * 50)
    print("测试3：API端点")
    print("=" * 50)

    import requests

    try:
        response = requests.get("http://localhost:5000/health", timeout=5)
        print(f"健康检查状态：{response.status_code}")
        print(f"响应：{response.json()}")
        print("\n✅ API测试完成\n")
    except Exception as e:
        print(f"❌ API测试失败：{e}")
        print("请先启动服务器：python bot_server.py\n")


if __name__ == "__main__":
    print("\n🚀 飞书文章机器人 - 本地测试\n")

    # 运行测试
    test_extract_article()
    test_ai_processing()

    # 可选：测试API（需要先启动服务器）
    # test_health_endpoint()

    print("=" * 50)
    print("所有测试完成！")
    print("=" * 50)
    print("\n下一步：")
    print("1. 配置环境变量（复制 .env.example 为 .env）")
    print("2. 部署到 Railway/Render")
    print("3. 配置飞书机器人")
    print("4. 开始使用！\n")
