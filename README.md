# 多Agent协同自动化运营系统

这是一个可运行的多 Agent 协同自动化运营系统示例，支持：

- Agent 协调中心
- 代码审查 Agent
- 任务管理 Agent
- 通讯协调 Agent
- 分析报告 Agent
- 中文文档
- 可选 FastAPI 服务
- 轻量级缓存与日志
- OpenAI / Anthropic 双 provider 兼容
- 无 API Key 时自动退化为本地 Mock 模式，便于直接运行

## 核心痛点

### 1. 代码审查效率低
使用代码审查 Agent 自动完成基础质量检查、安全隐患扫描、复杂度分析和改进建议生成。

### 2. 任务分发混乱
使用任务管理 Agent 对任务进行拆解、排序、依赖分析和进度追踪。

### 3. 团队沟通成本高
使用通讯协调 Agent 聚合消息、生成摘要、按优先级分发通知。

### 4. 决策缺少数据支持
使用分析报告 Agent 汇总结果、输出趋势和建议，辅助管理决策。

## 逻辑流程

```text
用户输入
  ↓
AgentCoordinator（调度中心）
  ├─ 代码审查 Agent
  ├─ 任务管理 Agent
  ├─ 通讯协调 Agent
  └─ 分析报告 Agent
  ↓
结果聚合
  ↓
报告输出 / API 返回
```

## 项目结构

```text
multi_agent_system/
├── main.py
├── coordinator.py
├── config.yaml
├── requirements.txt
├── agents/
├── utils/
├── models/
├── tests/
└── docs/
```

## 快速开始

### 1. 创建虚拟环境并安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

复制并修改 `config.yaml`：

```yaml
ai:
  provider: "mock"
```

如果要接入真实模型：

```yaml
ai:
  provider: "openai"
  api_key: "YOUR_KEY"
  model: "gpt-4o-mini"
```

或：

```yaml
ai:
  provider: "anthropic"
  api_key: "YOUR_KEY"
  model: "claude-3-5-sonnet-latest"
```

### 3. 运行示例

```bash
python main.py
```

### 4. 启动 API 服务

```bash
uvicorn main:app --reload
```

## 示例任务

### 代码审查

```python
from coordinator import AgentCoordinator

coordinator = AgentCoordinator.from_config("config.yaml")
result = coordinator.execute_task({
    "type": "code_review",
    "data": {
        "files": {
            "demo.py": "def add(a,b):\n return a+b"
        }
    }
})
print(result)
```

### 任务拆解

```python
result = coordinator.execute_task({
    "type": "task_analysis",
    "data": {
        "requirement": "实现一个支持用户登录、权限控制和审计日志的后台系统"
    }
})
```

## 说明

- 这是一个可扩展的项目骨架，适合继续接入真实业务系统。
- 默认会优先保证“可运行”和“结构完整”。
- 你可以在此基础上继续扩展数据库、权限、消息队列和前端界面。

## 许可证

MIT
