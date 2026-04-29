"""主入口：命令行演示 + FastAPI app"""

from fastapi import FastAPI
from pydantic import BaseModel
from typing import Any, Dict
from coordinator import AgentCoordinator
from utils.config import load_config

app = FastAPI(title="多Agent协同自动化运营系统", version="1.0.0")


class TaskRequest(BaseModel):
    task: Dict[str, Any]


@app.get("/")
def root():
    return {"message": "多Agent协同自动化运营系统正在运行"}


@app.post("/execute")
def execute_task(req: TaskRequest):
    coordinator = AgentCoordinator.from_config("config.yaml")
    return coordinator.execute_task(req.task)


def demo():
    coordinator = AgentCoordinator.from_config("config.yaml")

    examples = [
        {
            "type": "code_review",
            "data": {
                "files": {
                    "demo.py": "def add(a, b):\n    return a + b\n"
                }
            }
        },
        {
            "type": "task_analysis",
            "data": {
                "requirement": "实现一个支持用户登录、权限控制和审计日志的后台系统"
            }
        },
        {
            "type": "communication_summary",
            "data": {
                "content": "今天完成了核心模块开发、修复了两个高优先级缺陷，并确认了下周的发布计划。"
            }
        }
    ]

    for item in examples:
        print("=" * 80)
        print("TASK:", item["type"])
        result = coordinator.execute_task(item)
        print(result)


if __name__ == "__main__":
    demo()
