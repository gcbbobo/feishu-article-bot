# 飞书群机器人 - 微信文章自动收集

将微信公众号文章分享到飞书群，机器人自动提取内容、生成AI摘要和分类，并保存到多维表格。

**使用流程：**
```
微信文章 → 分享到飞书群 → 机器人自动处理 → 保存到多维表格
（3步完成，无需复制粘贴！）
```

---

## 方案对比

| 方式 | 步骤 | 成本 | 难度 |
|------|------|------|------|
| **本方案（飞书机器人）** | 3步 | 免费 | ⭐⭐ 中等 |
| 原生App | 4步 | 50元/月 | ⭐⭐⭐⭐ 复杂 |
| 复制粘贴到Coze | 6步+ | 免费 | ⭐ 简单但麻烦 |

---

## 你需要准备的

1. **飞书账号**（个人版免费）
2. **飞书多维表格**（创建好表格和字段）
3. **免费部署平台账号**（Railway/Render/Vercel 选一个）
4. **5分钟时间**完成配置

---

## 第一步：准备飞书多维表格

### 1. 创建多维表格

打开飞书 → 创建新表格 → 选择"多维表格"

### 2. 配置字段

添加以下字段（字段名必须完全一致）：

| 字段名 | 字段类型 | 说明 |
|--------|----------|------|
| 标题 | 文本 | 文章标题 |
| 摘要 | 文本 | AI生成的摘要 |
| 分类 | 单选 | 科技/生活/教育/娱乐/财经/健康/其他 |
| 链接 | 超链接 | 原文链接 |
| 作者 | 文本 | 公众号名称 |
| 发布时间 | 日期 | 文章发布时间 |
| 保存时间 | 日期时间 | 自动记录保存时间 |

### 3. 获取表格凭证

1. 打开表格，点击右上角 **"..." → "设置" → "高级设置"**
2. 复制 **App Token**（格式如：`YKYUbnveeaQiRvsb1BtcKoo2ntd`）
3. 从浏览器URL中获取 **Table ID**：
   - URL: `https://base.feishu.cn/base/xxxxxxxxxxxxx`
   - Table ID: `xxxxxxxxxxxxx`

---

## 第二步：创建飞书群机器人

### 方法A：使用群机器人（推荐，简单）

1. **创建群聊**
   - 飞书 → 创建新群 → 选"个人群聊"
   - 群名如"文章收集"

2. **添加群机器人**
   - 进入群聊 → 点击右上角 **"..." → "设置" → "群机器人"**
   - 点击 **"添加机器人" → "自定义机器人"**
   - 机器人名称："文章助手"
   - 复制 **Webhook地址**（格式如：`https://open.feishu.cn/open-apis/bot/v2/hook/xxxxxx`）

3. **（可选）添加机器人到现有群**
   - 可以在任何群里添加这个机器人
   - 甚至只有你一个人的群

### 方法B：使用自建应用（功能更强，略复杂）

如果需要更稳定的消息接收，可以用自建应用：

1. 访问 [飞书开放平台](https://open.feishu.cn/)
2. 创建企业自建应用
3. 获取 **App ID** 和 **App Secret**
4. 配置事件订阅（需要公网URL，部署后填写）

---

## 第三步：部署机器人服务

选择以下 **任意一个** 平台部署（都是免费的）：

### 推荐 A：Railway（最简单）

**优点：** 一键部署，有免费额度，国内访问较快

**步骤：**

1. **注册账号**
   - 访问 https://railway.app
   - 用 GitHub 账号登录

2. **Fork 本项目**
   - 访问 https://github.com/yourusername/feishu-article-bot
   - 点击 Fork 到你的账号

3. **一键部署**
   - 在 Railway 点击 "New Project" → "Deploy from GitHub repo"
   - 选择你 fork 的项目
   - 点击 Deploy

4. **配置环境变量**
   - 进入项目 → Variables → New Variable
   - 添加以下变量：

```
FEISHU_BOT_WEBHOOK=https://open.feishu.cn/open-apis/bot/v2/hook/xxxxxx  # 你的机器人Webhook
BITABLE_APP_TOKEN=你的AppToken
BITABLE_TABLE_ID=你的TableId
```

5. **获取公网地址**
   - 部署成功后，点击部署实例
   - 复制域名（如：`https://feishu-bot-production.up.railway.app`）

---

### 备选 B：Render（免费稳定）

**优点：** 免费额度 generous，适合长期使用

**步骤：**

1. **注册账号**
   - 访问 https://render.com
   - 用 GitHub 登录

2. **创建 Web Service**
   - 点击 "New" → "Web Service"
   - 连接你的 GitHub 仓库
   - 选择本项目的 `feishu_bot` 目录

3. **配置**
   - Runtime: Python 3
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `uvicorn bot_server:app --host 0.0.0.0 --port $PORT`

4. **环境变量**
   - 添加和 Railway 一样的环境变量

---

### 备选 C：Vercel（国内访问可能慢）

**优点：** 完全免费，无用量限制

**缺点：** 国内访问可能较慢

**步骤：**

1. 访问 https://vercel.com
2. Import GitHub 项目
3. Framework Preset: Other
4. Build Command: `pip install -r requirements.txt`
5. Output Directory: 留空
6. 添加环境变量

---

## 第四步：配置飞书机器人回调（关键！）

部署完成后，你需要告诉飞书机器人在哪里接收消息。

### 如果使用方法A（群机器人Webhook）

**不需要额外配置！** 部署后直接用。

但是机器人 **无法主动回复**（只能静默保存），这是Webhook的局限。

### 如果使用方法B（自建应用）

1. 进入 [飞书开放平台](https://open.feishu.cn/)
2. 找到你的应用 → "事件订阅"
3. **Request URL**: 填写 `https://你的域名/webhook`
   - 如：`https://feishu-bot-production.up.railway.app/webhook`
4. **订阅事件**：添加 `im.message.receive_v1`（接收消息）
5. 点击 "验证" 保存

---

## 第五步：开始使用！

### 使用流程

1. **在微信中打开公众号文章**

2. **点击右上角 "..." → "分享到飞书"**

3. **选择你的群聊**（添加了机器人的群）

4. **机器人自动处理：**
   - 🤖 提取文章内容
   - 🧠 生成摘要和分类
   - 💾 保存到多维表格
   - ✅ 发送成功消息

---

## 常见问题

### Q1: 机器人没有反应？

**检查清单：**
1. 部署是否成功？访问 `https://你的域名/health` 看看是否返回 `{"status": "ok"}`
2. 环境变量是否配置正确？特别是 `FEISHU_BOT_WEBHOOK`
3. 飞书机器人是否有权限？确保机器人在群里

### Q2: 文章提取失败？

- 部分文章有反爬机制，可能提取不到完整内容
- 机器人会发送失败消息，你可以手动复制链接到多维表格

### Q3: 分类不准？

- 当前是简单的关键词匹配，不是真正的AI
- 如果需要更准确，可以接入 OpenAI/ Claude API（需要配置 `OPENAI_API_KEY`）

### Q4: Railway 免费额度够吗？

- Railway 免费版：每月 $5 或 500 小时运行时间
- 个人使用完全够用（每天看20篇文章，一个月也花不完）

### Q5: 可以同时在多个群使用吗？

- 可以！把同一个机器人加到多个群就行
- 所有群的文章都会保存到同一个多维表格

---

## 高级配置（可选）

### 启用真正的AI摘要（使用OpenAI）

1. 获取 OpenAI API Key: https://platform.openai.com
2. 在环境变量中添加：`OPENAI_API_KEY=sk-xxxxxx`
3. 重启服务

### 修改代码自定义功能

你可以修改 `bot_server.py` 来：
- 添加更多字段
- 修改分类规则
- 添加关键词过滤
- 发送到多个表格

修改后推送到 GitHub，Railway/Render 会自动重新部署。

---

## 费用总结

| 项目 | 费用 | 说明 |
|------|------|------|
| 飞书账号 | 免费 | 个人版 |
| 多维表格 | 免费 | 无限制 |
| Railway部署 | 免费 | 每月$5额度 |
| OpenAI API | 可选 | 不用也OK |
| **总计** | **0元** | 完全免费！ |

---

## 需要帮助？

遇到问题可以：
1. 查看日志：Railway/Render 控制台有详细日志
2. 检查 `/health` 端点确认服务运行正常
3. 重新检查环境变量配置

---

**现在就开始部署吧！整个过程只需要5-10分钟。** 🚀
