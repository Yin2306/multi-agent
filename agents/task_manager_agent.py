"""任务管理 Agent"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from loguru import logger

from .base_agent import BaseAgent


class TaskManagerAgent(BaseAgent):
    def __init__(self, name: str, config: Dict[str, Any], llm_client: Any, cache_manager: Optional[Any] = None):
        super().__init__(name, config, llm_client, cache_manager)
        self.priority_algorithm = config.get("priority_algorithm", "weighted")
        self.auto_assign = config.get("auto_assign", True)
        self.tasks: Dict[str, Dict[str, Any]] = {}

    def get_system_prompt(self) -> str:
        return (
            "你是项目管理专家。请对需求进行任务拆解、优先级排序、依赖分析与执行建议生成。"
            "输出尽量结构化，适合自动化系统处理。"
        )

    def process(self, task: Dict[str, Any]) -> Dict[str, Any]:
        action = task.get("action") or task.get("type", "analyze")
        data = task.get("data", task)

        if action in {"create", "task_create"}:
            return self._create_task(data)
        if action in {"prioritize", "task_prioritize"}:
            return self._prioritize_tasks(data)
        if action in {"analyze", "task_analysis"}:
            return self._analyze_requirements(data)
        if action in {"track", "task_track"}:
            return self._track_progress(data)

        return {"success": False, "error": f"未知操作: {action}"}

    def _create_task(self, data: Dict[str, Any]) -> Dict[str, Any]:
        title = data.get("title", "未命名任务")
        description = data.get("description", "")
        deadline = data.get("deadline")
        assignee = data.get("assignee")

        task_id = f"TASK-{len(self.tasks) + 1:04d}"
        task_obj = {
            "id": task_id,
            "title": title,
            "description": description,
            "deadline": deadline,
            "assignee": assignee,
            "status": "pending",
            "created_at": datetime.now().isoformat(),
            "analysis": self._quick_analysis(title, description, deadline),
        }
        self.tasks[task_id] = task_obj
        return {"success": True, "task": task_obj}

    def _quick_analysis(self, title: str, description: str, deadline: Optional[str]) -> Dict[str, Any]:
        prompt = (
            f"分析以下任务并返回 JSON：标题={title}，描述={description}，截止日期={deadline or '未设置'}。"
            "字段包括 complexity, estimated_hours, required_skills, dependencies, priority。"
        )
        try:
            resp = self.call_llm(prompt, max_tokens=500)
            return {"llm_analysis": resp.get("content", "")}
        except Exception:
            return {
                "complexity": "medium",
                "estimated_hours": 8,
                "required_skills": ["analysis", "implementation"],
                "dependencies": [],
                "priority": "medium",
            }

    def _prioritize_tasks(self, data: Dict[str, Any]) -> Dict[str, Any]:
        tasks = data.get("tasks") or list(self.tasks.values())
        if not tasks:
            return {"success": True, "prioritized_tasks": [], "message": "没有任务"}

        algo = self.priority_algorithm
        if algo == "deadline":
            ordered = sorted(tasks, key=self._deadline_key)
        elif algo == "impact":
            ordered = sorted(tasks, key=self._impact_key, reverse=True)
        else:
            ordered = sorted(tasks, key=self._weighted_key, reverse=True)

        return {
            "success": True,
            "algorithm": algo,
            "prioritized_tasks": ordered,
        }

    def _weighted_key(self, task: Dict[str, Any]) -> float:
        score = 0.0
        dl = self._deadline_key(task)
        if dl != datetime.max:
            delta = (dl - datetime.now()).days
            score += max(0, 60 - delta * 5)
        analysis = task.get("analysis", {})
        priority = str(analysis.get("priority", "medium")).lower()
        if priority == "high":
            score += 40
        elif priority == "medium":
            score += 20
        return score

    def _deadline_key(self, task: Dict[str, Any]) -> datetime:
        deadline = task.get("deadline")
        if not deadline:
            return datetime.max
        try:
            return datetime.fromisoformat(deadline)
        except Exception:
            return datetime.max

    def _impact_key(self, task: Dict[str, Any]) -> int:
        analysis = task.get("analysis", {})
        complexity = str(analysis.get("complexity", "medium")).lower()
        return {"simple": 1, "medium": 2, "complex": 3}.get(complexity, 2)

    def _analyze_requirements(self, data: Dict[str, Any]) -> Dict[str, Any]:
        requirement = data.get("requirement", "")
        if not requirement:
            return {"success": False, "error": "需求为空"}

        prompt = (
            f"请将以下需求拆解为 3-8 个任务，并输出 JSON：\n{requirement}\n"
            "字段：tasks(数组，包含 name, description, hours, priority, dependencies)，"
            "execution_plan，risks。"
        )
        try:
            resp = self.call_llm(prompt, max_tokens=1200)
            return {
                "success": True,
                "requirement": requirement,
                "analysis": resp.get("content", ""),
                "generated_at": datetime.now().isoformat(),
            }
        except Exception as exc:
            logger.warning(f"LLM 需求分析失败，返回规则结果: {exc}")
            return {
                "success": True,
                "requirement": requirement,
                "analysis": {
                    "tasks": [
                        {"name": "需求分析", "hours": 2, "priority": 5, "dependencies": []},
                        {"name": "方案设计", "hours": 4, "priority": 4, "dependencies": ["需求分析"]},
                        {"name": "功能实现", "hours": 8, "priority": 5, "dependencies": ["方案设计"]},
                        {"name": "测试验收", "hours": 3, "priority": 4, "dependencies": ["功能实现"]},
                    ],
                    "execution_plan": "先分析再设计，然后实现，最后测试验收。",
                    "risks": ["需求变更", "依赖阻塞", "测试覆盖不足"],
                },
                "generated_at": datetime.now().isoformat(),
            }

    def _track_progress(self, data: Dict[str, Any]) -> Dict[str, Any]:
        task_id = data.get("task_id")
        if task_id and task_id in self.tasks:
            task = self.tasks[task_id]
            created = datetime.fromisoformat(task["created_at"])
            elapsed_hours = (datetime.now() - created).total_seconds() / 3600
            estimated = float(task.get("analysis", {}).get("estimated_hours", 0) or 0)
            progress = min(100.0, (elapsed_hours / estimated * 100)) if estimated > 0 else 0.0
            return {
                "success": True,
                "task_id": task_id,
                "title": task["title"],
                "status": task["status"],
                "progress": f"{progress:.1f}%",
                "elapsed_hours": round(elapsed_hours, 2),
                "estimated_hours": estimated,
            }

        total = len(self.tasks)
        completed = len([t for t in self.tasks.values() if t.get("status") == "completed"])
        in_progress = len([t for t in self.tasks.values() if t.get("status") == "in_progress"])
        return {
            "success": True,
            "total_tasks": total,
            "completed": completed,
            "in_progress": in_progress,
            "pending": total - completed - in_progress,
            "completion_rate": f"{(completed / total * 100):.1f}%" if total else "0%",
        }
