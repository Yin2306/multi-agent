"""Agent 协调中心"""

from __future__ import annotations

from typing import Dict, Any, Optional
from loguru import logger

from agents.base_agent import BaseAgent
from agents.code_review_agent import CodeReviewAgent
from agents.task_manager_agent import TaskManagerAgent
from agents.communication_agent import CommunicationAgent
from agents.analytics_agent import AnalyticsAgent

from utils.config import load_config
from utils.cache import CacheManager
from utils.llm_client import LLMClient
from utils.logger import setup_logger


class AgentCoordinator:
    """调度中心，负责任务路由、聚合和统一输出"""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        setup_logger(
            level=config.get("system", {}).get("log_level", "INFO"),
            log_file=config.get("system", {}).get("log_file", "./logs/agent_system.log"),
        )

        self.cache = CacheManager(config)
        self.llm_client = LLMClient(config.get("ai", {}))

        agent_cfg = config.get("agents", {})
        self.code_review_agent = CodeReviewAgent(
            "代码审查Agent",
            agent_cfg.get("code_review", {}),
            self.llm_client,
            self.cache,
        )
        self.task_manager_agent = TaskManagerAgent(
            "任务管理Agent",
            agent_cfg.get("task_manager", {}),
            self.llm_client,
            self.cache,
        )
        self.communication_agent = CommunicationAgent(
            "沟通协调Agent",
            agent_cfg.get("communication", {}),
            self.llm_client,
            self.cache,
        )
        self.analytics_agent = AnalyticsAgent(
            "分析报告Agent",
            agent_cfg.get("analytics", {}),
            self.llm_client,
            self.cache,
        )

        self.agents = {
            "code_review": self.code_review_agent,
            "task_analysis": self.task_manager_agent,
            "task_manage": self.task_manager_agent,
            "communication_summary": self.communication_agent,
            "notification": self.communication_agent,
            "analytics": self.analytics_agent,
        }

    @classmethod
    def from_config(cls, path: str = "config.yaml") -> "AgentCoordinator":
        return cls(load_config(path))

    def execute_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        task_type = task.get("type", "unknown")
        logger.info(f"协调中心收到任务: {task_type}")

        if task_type in self.agents:
            agent = self.agents[task_type]
            result = agent.execute(task)
            return self._wrap_result(task_type, result)

        # 复合任务：一次触发多个 Agent
        if task_type == "full_review":
            return self._run_full_review(task)

        return {
            "success": False,
            "task_type": task_type,
            "error": f"未知任务类型: {task_type}",
        }

    def _run_full_review(self, task: Dict[str, Any]) -> Dict[str, Any]:
        data = task.get("data", {})
        code_result = self.code_review_agent.execute({"type": "code_review", "data": data})
        task_result = self.task_manager_agent.execute({
            "type": "task_analysis",
            "data": {"requirement": data.get("requirement", "请根据代码审查结果生成任务")}
        })
        comm_result = self.communication_agent.execute({
            "type": "communication_summary",
            "data": {"content": "请汇总当前项目审查结果与任务安排。"}
        })
        analytics_result = self.analytics_agent.execute({
            "type": "analytics_report",
            "data": {
                "sources": {
                    "code_review": code_result,
                    "task_manager": task_result,
                    "communication": comm_result,
                }
            }
        })
        return {
            "success": True,
            "task_type": "full_review",
            "data": {
                "code_review": code_result,
                "task_analysis": task_result,
                "communication": comm_result,
                "analytics": analytics_result,
            }
        }

    def _wrap_result(self, task_type: str, result: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "success": result.get("success", True),
            "task_type": task_type,
            "result": result,
        }

    def statistics(self) -> Dict[str, Any]:
        return {
            "code_review": self.code_review_agent.get_statistics(),
            "task_manager": self.task_manager_agent.get_statistics(),
            "communication": self.communication_agent.get_statistics(),
            "analytics": self.analytics_agent.get_statistics(),
        }
