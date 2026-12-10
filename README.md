# ArchPilot — AI 辅助软件架构分析与决策平台

> **SCUT《软件体系结构》课程大作业（主题：AI + 软件体系结构）**
> 一体化单仓库（Monorepo）前后端完整原型：融合 **本地软件架构知识库 RAG**、**ISO/IEC 25010 质量属性诊断**、**多智能体 ATAM 权衡评审**、**标准 ADR 自动生成** 与 **Baseline 对比实验模块**。

---

## 1. 系统核心功能

1. **架构诊断分析 (`/api/analyze`)**
   - 支持粘贴业务需求、现有架构说明或项目目录结构，内置 3 个典型基准案例一键填充。
   - 实时检索本地软件体系结构知识库（15 条结构化架构风格、质量属性战术、架构反模式与方法论卡片），展示 RAG 命中依据。
   - 自动生成并渲染 **Mermaid 架构拓扑图**（含断网自动降级 SVG 渲染）、**ISO/IEC 25010 五维质量属性雷达图**、**风险与反模式卡片**及分阶段重构建议。
2. **多智能体 ATAM 权衡与 ADR 决策 (`/api/decide`)**
   - 用户通过滑块动态调节 5 项质量属性权重（性能 / 可用性 / 可扩展性 / 安全性 / 成本与交付）。
   - 模拟 **首席架构师 / 性能与高可用专家 / 成本与交付评审官** 三位专家智能体协同评审，输出 3 套差异化候选架构方案及加权适配度。
   - 自动构建 **ATAM 权衡矩阵**（明确标注敏感点 Sensitivity Points 与权衡点 Tradeoff Points），一键导出标准 **ADR Markdown (`.md`)** 文档。
3. **Baseline vs ArchPilot 效果对比实验 (`/api/evaluate`)**
   - 直接服务课程答辩的“效果怎样”部分：对比通用大模型直接问答（Baseline）与 ArchPilot 工作流在 4 个核心维度上的量化得分与耗时增益。
   - 内置分组柱状图可视化，并支持 **一键导出 CSV 实验数据** 用于报告制表。
4. **双模式运行（在线大模型 + 离线防断网演练）**
   - **在线模式**：兼容 DeepSeek、通义千问（DashScope）、硅基流动、OpenAI 或本地 Ollama，支持 `.env` 配置或直接在页面右上角弹窗填入 API Key。
   - **离线演练模式**：无需 API Key、零网络依赖即可完整体验所有界面、动态权重计算、图表与 ADR 导出，非常适合课堂答辩防断网。

---

## 2. 系统分层架构与目录结构（单仓库 Monorepo）

```text
arch-copilot/
├── run.py                           # 一键启动入口（同时托管 REST API 与前端页面）
├── requirements.txt                 # Python 精简依赖清单
├── .env.example                     # 环境变量模板（切勿将含真实 Key 的 .env 提交！）
├── backend/
│   └── app/
│       ├── main.py                  # 接口路由层（FastAPI REST API + OpenAPI 文档 + 静态托管）
│       ├── config.py                # 配置管理层
│       ├── schemas.py               # Pydantic 强类型数据契约层
│       ├── knowledge/
│       │   ├── kb_data.json         # 本地软件体系结构知识库（15 条核心条目）
│       │   └── retriever.py         # 轻量可解释 TF-IDF + 标签加权 RAG 检索器
│       ├── storage/
│       │   └── history_repo.py      # SQLite 持久化仓储层（自动保存分析/决策/评测记录）
│       └── services/
│           ├── llm_client.py        # 统一异步 OpenAI 兼容大模型客户端
│           ├── prompts.py           # 架构分析 / 多智能体 ATAM / 对比评测结构化 Prompt
│           ├── analyzer.py          # 架构诊断编排服务
│           ├── decision_engine.py   # 多智能体 ATAM 权衡与 ADR 生成引擎
│           ├── evaluator.py         # Baseline vs ArchPilot 评测服务
│           └── demo_data.py         # 3 套课程基准案例与离线演练数据
└── frontend/
    ├── index.html                   # 单页应用入口
    ├── styles.css                   # 现代技术风 UI 样式
    └── app.js                       # 前端交互、纯 SVG 雷达/柱状图与 Mermaid 降级渲染
```

---

## 3. 快速启动（30 秒运行）

### 方式一：直接运行（推荐，本机依赖已就绪）
```bash
cd arch-copilot
python run.py
```
启动后在浏览器打开：**http://127.0.0.1:8000**

### 方式二：队友在新电脑上安装依赖运行
```bash
cd arch-copilot
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
python run.py
```

### 配置真实大模型 API（可选）
- **方法 A（页面配置，最简单）**：点击页面右上角 `⚙ 模型 / API 配置`，勾选取消“离线演练模式”，选择 DeepSeek / 通义千问等并填入 API Key 即可（仅存浏览器本地，不会污染源码）。
- **方法 B（服务端 `.env`）**：复制 `.env.example` 为 `.env` 并填写 `LLM_API_KEY`、`LLM_BASE_URL`、`LLM_MODEL`。

---

## 4. 提交大作业前检查清单
- [ ] 确认压缩包中**不包含** `.env` 文件（避免泄露个人 API Key）。