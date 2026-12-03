# 基于 LangGraph 的本地办公助手 Agent

一个基于本地大模型的办公助手 Agent：用户用自然语言提需求，模型自己判断该调用哪个工具，并通过 LangGraph 的条件边完成多步工具调用。

项目提供三种使用方式：

- `office_agent.py`: 命令行多轮对话，保留上下文；
- `web.py`: Streamlit 网页界面，通过 FastAPI 调用 Agent；
- `api.py`: FastAPI 后端，提供 `POST /agent` 接口。

## 核心功能

- 接入四个工具：当前时间、读文件、计算器、写文件；
- 模型根据问题自主选择工具，不需要再在代码里面写死流程；
- LangGraph 条件边控制 `llm_call -> tool_node -> llm_call` 循环；
- 命令行支持多轮记忆；
- FastAPI + Streamlit 提供网页演示；
- Docker 容器化后端，支持通过环境变量切换 Ollama 地址；
- 读文件限制在项目目录内，写文件限制在 `outputs/` 内；
- 计算器使用 AST 白名单，不使用 `eval`。

## 系统架构
```mermaid
flowchart LR
    A[用户问题] --> B[Streamlit 前端]
    B --> C[FastAPI /agent]
    C --> D[LangGraph]
    D --> E[llm_call]
    E -->|有 tool_calls| F[tool_node]
    F --> G[时间/读文件/计算器/写文件]
    G --> E
    E -->|无 tool_calls| H[最终答案]
    E --> I[Ollama qwen2.5:3b]
```

## 项目结构

| 文件 | 作用 |
| --- | --- |
| `graph_demo.py` | LangGraph 图：`llm_call`、`tool_node`、条件边 |
| `my_tools.py` | 四个工具及路径边界、AST 计算逻辑 |
| `office_agent.py` | 命令行多轮对话入口 |
| `api.py` | FastAPI 后端，提供 `/agent` 接口 |
| `web.py` | Streamlit 聊天界面 |
| `requirements.txt` | Python 依赖清单 |
| `Dockerfile` | 后端镜像构建脚本 |
| `docs/note.txt` | 读文件工具的测试文档 |
| `test_security.py` | 安全测试脚本：20 条越权路径 + 10 条计算器注入用例，直测工具层（绕过 LLM、确定性测试），含自动构造软链接 |
| `outputs/` | 写文件工具的输出目录，不提交 Git |

## 技术栈

- 大模型：Ollama + Qwen2.5:3b
- Agent 编排：LangGraph + Langchain
- 后端：FastAPI + Uvicorn
- 前端：Streamlit
- 容器化：Docker
- 工具：时间、文件读写、AST 计算器

## 本地运行

### 1. 准备 Ollama

```powershell
ollama pull qwen2.5:3b
```

确认 Ollama 已启动，默认地址为 `http://127.0.0.1:11434`。

### 2. 创建虚拟环境并安装依赖

```powershell
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

### 3. 启动后端

```powershell
python -m uvicorn api:app --port 8000
```

接口文档：http://127.0.0.1:8000/docs

### 4. 启动前端

```powershell
python -m streamlit run web.py
```

浏览器打开 http://localhost:8501。

### 5. 可选：命令行多轮版

```powershell
python office_agent.py
```

## Docker 运行容器

构建镜像：

```powershell
docker build -t ai-agent-assistant .
```

运行容器：

```powershell
docker run --rm --name agent-assistant -p 8000:8000 -e OLLAMA_BASE_URL=http://host.docker.internal:11434 ai-agent-assistant
```

## 环境变量

| 变量 | 默认值 | 作用 |
| --- | --- | --- |
| `OLLAMA_BASE_URL` | `http://127.0.0.1:11434` | 模型服务地址  |
| `AGENT_API_URL` | `http://127.0.0.1:8000/agent` | 前端请求的后端地址  |

## API

### `POST /agent`

请求：

```json
{
    "question": "现在几点了？"
}
```

响应：

```json
{
    "question": "现在几点了？",
    "answer": "现在的时间是 2026-11-30 20:04:24。"
}
```

## 安全与边界

- `read_file` 只能读取项目根目录内的文件；
- `write_file` 只能写入 `outputs/`，越界路径会被拒绝；
- `calculator` 只允许数字、括号和 `+ - * / **`，指数范围限制在 `-100 到 100`；
- 工具不存在或执行异常时返回友好提示，不会让图直接崩溃。
- `test_security.py` 对工具层做了确定性安全测试：20 条越权路径用例（相对穿越、编码变体、绝对路径、UNC、软链接外指等）全部未越权；计算器 10 条用例含 3 条合法对照 + 7 条非法输入，非法输入全部拒绝或异常兜底。

## 已知限制

- Web 端目前是单轮请求，界面保留聊天记录，但每次只把当前问题发给后端；
- `office_agent.py` 才支持真正的多轮上下文。
- 3b 小模型对自然语言歧义敏感，例如不加引号的 `5-4` 可能被当成减法，写文件时建议把内容加引号。
- Docker 容器里的 `outputs/` 是容器内目录，容器删除后写入结果不会保留；需要持久化时可挂载 volume
- 公网部署未完成

## 和项目①的区别

项目① 是 RAG 文档问答：重点在文档解析、切块、向量检索和基于资料生成答案；

项目② 是 Agent 工具调用：重点在模型自主选择工具、LangGraph 状态机、多步执行和多轮对话

两个项目分别体现了“检索增强生成”和“Agent 编排”两条不同的 AI 应用能力。