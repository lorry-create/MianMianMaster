# 面面俱到 MianMianMaster

> AI 驱动的智能面试平台：简历定制出题 · 文字/语音模拟面试 · 6 维能力画像 · 岗位匹配 · 能力提升 · 面试社区

基于 **Vue 3 + TypeScript + FastAPI + LangGraph** 的前后端分离全栈项目，为求职者提供从「模拟面试 → 多维评估 → 针对性提升」的完整闭环。

## ✨ 功能模块

| 模块 | 说明 |
|---|---|
| 🎯 **面试实战（AI 面试官）** | 上传 PDF/DOCX 简历 + 目标 JD，AI 定制题单；文字流式面试、全真语音连线；压力型/温和型/引导型三种面试官人设；回答思路提示、编辑回退重答、开场白重生成；**3 轮递进面试**（初面 → 深挖 → 终面） |
| 📊 **能力画像与报告** | 单轮 6 维画像（专业能力/执行力/逻辑/沟通/成长/协作）雷达图，跨场次时间加权综合画像；自动生成多维面试报告并支持 Markdown 导出 |
| 📷 **面试监控** | 本地摄像头预览 + FACS 微表情实时曲线与情绪占比（画面仅本地渲染） |
| 📚 **经典题库速刷** | 技术/行为/压力面试攻略与岗位专属题库、错题本、收藏 |
| 🎮 **游戏式面试** | 关卡挑战、成就与排行榜 |
| 🧭 **岗位匹配与能力提升** | 职业测评、岗位匹配度分析、学习路径 |
| 💬 **面试社区 & 知识库** | 经验分享、课程、分类知识资源 |
| 👤 **个人中心** | 简历诊断、面试记录、能力雷达 |

## 🏗️ 技术栈

- **前端**：Vue 3 · TypeScript · Vite · Pinia · Vue Router · Tailwind CSS · ECharts · Chart.js
- **后端**：FastAPI · SQLAlchemy 2 · JWT 鉴权 · SQLite（开发）/ PostgreSQL（生产）
- **AI**：LangGraph 状态机 · LangChain-OpenAI（兼容 DeepSeek / 通义 / 智谱 / OpenAI 等）· Smart/Fast/Voice 三通道模型 · SSE 流式输出 · Web Audio VAD 语音连线
- **解析**：PyMuPDF · python-docx
- **部署**：Docker + Nginx 反向代理

## 📁 目录结构

```text
.
├── frontend/   # Vue 3 前端（含 deploy/ Nginx + Dockerfile）
└── backend/    # FastAPI 后端（含 tests/、Dockerfile）
```

## 🚀 本地运行

**后端**
```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.docker.txt
cp .env.example .env          # 按需填写 SECRET_KEY 及大模型 Key
uvicorn src.main:app --reload --port 8000
```
接口文档：http://127.0.0.1:8000/docs ，演示账号：`13800138000` / `123456`

**前端**
```bash
cd frontend
npm install
npm run dev                    # http://localhost:9000 ，/api 自动代理到 8000
```

## 🤖 大模型配置

任选其一：
1. 登录后进入「面试实战」→「AI 模型设置」，填写 Base URL / 模型名 / API Key（仅保存在浏览器本地）。
2. 在 `backend/.env` 中配置 `SMART_LLM_*`、`FAST_LLM_*`、`VOICE_LLM_*` 作为服务端默认。

> 语音面试与摄像头需在 `localhost` 或 HTTPS 环境下浏览器才允许授权。

## ✅ 测试

```bash
cd backend && python -m pytest -q      # 7 个集成测试（含 AI 面试全流程，LLM 已 mock）
cd frontend && npm run build           # vue-tsc 类型检查 + 生产构建
```

## 🐳 Docker 部署

后端 `backend/Dockerfile`（Python 3.11，SQLite 持久化到 `/app/data`），前端 `frontend/deploy/Dockerfile`（Nginx，已配置 `/api` 反向代理、SSE 不缓冲、15MB 上传）。两个容器置于同一 Docker 网络，对外暴露一个端口即可。
