# Story Extractor

通过多轮 AI 对话，将员工的工作经历萃取为结构完整、情感真挚的故事。

## 工作流程

AI 按照 8 阶段状态机逐步引导对话：

```
ONBOARDING → MATERIAL → EVENT_LINE → EMOTION_LINE → THOUGHT_LINE → OUTLINE → POLISH → DONE
```

| 阶段 | 说明 |
|------|------|
| ONBOARDING | 破冰，收集称呼/部门/岗位 |
| MATERIAL | 确认故事素材，判断单事件/多事件 |
| EVENT_LINE | 挖掘事件线：起因 → 困境 → 转折 → 结果 |
| EMOTION_LINE | 锁定情绪变化和情绪高点 |
| THOUGHT_LINE | 提炼成长感悟和核心金句 |
| OUTLINE | 生成结构化大纲，用户确认 |
| POLISH | 打磨润色，优化叙事技巧 |
| DONE | 输出 1500-2000 字完整故事 |

## 技术栈

- **后端**: FastAPI + SQLAlchemy (async) + PostgreSQL
- **AI**: DeepSeek API
- **集成**: 飞书 Bot

## 快速开始

### 1. 环境准备

```bash
# Python 3.11+
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# PostgreSQL（任选一种）
# 方式 A: Docker
docker compose up -d postgres
# 方式 B: 本地安装
brew install postgresql@16
```

### 2. 配置

```bash
cp .env.example .env
# 编辑 .env 填入你的配置:
#   DEEPSEEK_API_KEY=sk-xxx
#   DATABASE_URL=postgresql+asyncpg://story:story123@localhost:5432/story_extractor
```

### 3. 初始化数据库

```bash
alembic upgrade head
```

### 4. 启动

```bash
make dev
# 或: uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

访问 http://localhost:8000 使用生产界面，或 http://localhost:8000/static/test.html 使用交互测试界面。

## 交互测试界面

`/static/test.html` 提供完整的测试环境：

- 独立的用户创建页面，输入信息后自动创建会话
- 多会话管理，支持切换、删除历史会话
- 实时状态机可视化，跟踪当前阶段
- 会话历史自动恢复（localStorage）
- AI 思考中提示

## API

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/v1/users` | 创建用户 |
| GET | `/api/v1/users/{id}` | 获取用户 |
| POST | `/api/v1/conversations` | 创建对话 |
| GET | `/api/v1/conversations?user_id={id}` | 列出用户的对话 |
| GET | `/api/v1/conversations/{id}` | 获取对话详情（含消息） |
| DELETE | `/api/v1/conversations/{id}` | 删除对话 |
| POST | `/api/v1/conversations/{id}/messages` | 发送消息（返回 AI 回复 + 当前阶段） |
| POST | `/api/v1/feishu/callback` | 飞书事件回调 |

## 项目结构

```
├── app/
│   ├── models/          # SQLAlchemy 模型
│   ├── routers/         # API 路由
│   ├── schemas/         # Pydantic 模型
│   ├── services/        # 业务逻辑（状态机、Prompt引擎、DeepSeek客户端）
│   └── utils/           # 工具函数（阶段标签解析）
├── static/              # 前端静态文件
│   ├── index.html       # 生产界面
│   ├── test.html        # 交互测试界面
│   └── js/app.js
├── tests/               # 测试
├── alembic/             # 数据库迁移
└── cli.py               # CLI 管理工具
```
