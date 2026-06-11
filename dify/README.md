# Dify Chatflow — 故事萃取器

## 导入方式

### 方式 A：DSL 文件导入（推荐）

1. Dify 后台 → 创建 → **导入 DSL 文件**
2. 选择 `story-extractor-chatflow.yml`
3. 导入后需要做的调整：

### 方式 B：手动搭建

如果 DSL 导入遇到版本兼容问题，按下面的节点结构手动搭建。

---

## 导入后必做调整

### 1. 配置 LLM 模型

每个 LLM 节点需要选择已配置的模型提供商：
- 选中节点 → 模型 → 选择 DeepSeek / OpenAI / Claude
- 推荐：DeepSeek V3 或 Claude 3.5 Sonnet

### 2. 设置对话开场白

应用设置 → 对话开场白：
```
你好！我是你的故事萃取助手，我会像朋友聊天一样，帮你把一段工作经历变成一个精彩的故事。先认识一下你吧，怎么称呼？
```

### 3. 配置飞书同步（可选）

如果需要在 DONE 阶段自动同步到飞书多维表格：
- 编辑 `http-feishu` 节点 → URL → 改为 `https://你的域名/api/v1/coze/story`
- 需要先部署 story-extractor 后端（见项目根目录 README）

如果不需要飞书同步：
- 删掉 `if-feishu` 和 `http-feishu` 节点
- `assigner-update` → 直接连到 `answer`

---

## Chatflow 结构

```
START
  │
  ▼
[初始化变量]        ← 会话变量: current_stage, user_name 等
  │
  ▼
┌─────────────────────────────────────────────┐
│  阶段路由 (IF-ELSE)                          │
│                                             │
│  ONBOARDING  → LLM(破冰与信息采集)            │
│  MATERIAL    → LLM(素材确认与形态判断)         │
│  EVENT_LINE  → LLM(事件线挖掘)                │
│  EMOTION_LINE→ LLM(情绪线挖掘)                │
│  THOUGHT_LINE→ LLM(思想线挖掘)                │
│  OUTLINE     → LLM(大纲确认与生成)             │
│  POLISH      → LLM(打磨与润色)                │
│  DONE        → LLM(最终输出故事)              │
└──────────────┬──────────────────────────────┘
               │
               ▼
     [Code: 阶段标签解析]
       提取 [STAGE:xxx]
       清除标签 → 干净文本
               │
               ▼
     [更新阶段变量]
       current_stage ← new_stage
               │
               ▼
     [IF-ELSE: current_stage == DONE?]
        │              │
       Yes            No
        │              │
        ▼              │
  [HTTP: 飞书多维表格]  │
        │              │
        ▼              ▼
        [ANSWER: 返回给用户]
```

---

## 会话变量

| 变量 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| current_stage | string | ONBOARDING | 控制阶段流转 |
| user_name | string | "" | 员工称呼 |
| user_department | string | "" | 部门 |
| user_position | string | "" | 岗位 |
| story_type | string | "" | single / multi |
| story_title | string | "" | 故事标题 |
| core_theme | string | "" | 核心主旨 |

---

## 本地测试（自部署 Dify）

```bash
git clone https://github.com/langgenius/dify.git
cd dify/docker
docker compose up -d
```

访问 http://localhost，初始设置后即可导入此 DSL。

---

## 与 Coze 版对比

| 功能 | Coze | Dify |
|------|------|------|
| 对话存储 | ❌ 不保留 | ✅ 后台完整保存 |
| 阶段追踪 | 隐含在 prompt 里 | 显式会话变量 |
| 私有化部署 | ❌ | ✅ Docker 一行命令 |
| 数据导出 | ❌ | ✅ 支持导出 |
| 费用 | 免费有额度 | 自部署只花 API 费 |
