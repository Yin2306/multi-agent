"""Agent 基类"""

from __future__ import annotations

import hashlib
import json
import time
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, Optional

from loguru import logger


class BaseAgent(ABC):
    def __init__(
        self,
        name: str,
        config: Dict[str, Any],
        llm_client: Any,
        cache_manager: Optional[Any] = None,
    ):
        self.name = name
        self.config = config
        self.llm_client = llm_client
        self.cache_manager = cache_manager
        self.stats = {
            "total_tasks": 0,
            "successful_tasks": 0,
            "failed_tasks": 0,
            "total_tokens": 0,
            "total_time": 0.0,
            "cache_hits": 0,
            "cache_misses": 0,
        }

    @abstractmethod
    def process(self, task: Dict[str, Any]) -> Dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def get_system_prompt(self) -> str:
        raise NotImplementedError

    def execute(self, task: Dict[str, Any]) -> Dict[str, Any]:
        started = time.time()
        self.stats["total_tasks"] += 1
        cache_key = self._generate_cache_key(task)

        try:
            if self.cache_manager and self.config.get("cache_ttl", 0) > 0:
                cached = self.cache_manager.get(cache_key)
                if cached is not None:
                    self.stats["cache_hits"] += 1
                    return cached
                self.stats["cache_misses"] += 1

            result = self.process(task)
            result.setdefault("success", True)
            result["agent"] = self.name
            result["timestamp"] = datetime.now().isoformat()
            result["execution_time"] = round(time.time() - started, 4)

            if self.cache_manager and self.config.get("cache_ttl", 0) > 0:
                self.cache_manager.set(cache_key, result, ttl=self.config["cache_ttl"])

            self.stats["successful_tasks"] += 1
            self.stats["total_time"] += result["execution_time"]
            return result
        except Exception as exc:
            logger.exception(f"[{self.name}] 执行失败: {exc}")
            self.stats["failed_tasks"] += 1
            return {
                "success": False,
                "agent": self.name,
                "error": str(exc),
                "timestamp": datetime.now().isoformat(),
                "execution_time": round(time.time() - started, 4),
            }

    def call_llm(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
    ) -> Dict[str, Any]:
        response = self.llm_client.complete(
            prompt=prompt,
            system_prompt=system_prompt or self.get_system_prompt(),
            max_tokens=max_tokens or self.config.get("max_tokens", 2000),
            temperature=temperature if temperature is not None else self.config.get("temperature", 0.3),
        )
        if isinstance(response, dict) and "usage" in response:
            self.stats["total_tokens"] += int(response["usage"].get("total_tokens", 0))
        return response

    def _generate_cache_key(self, task: Dict[str, Any]) -> str:
        task_str = json.dumps(task, ensure_ascii=False, sort_keys=True, default=str)
        return hashlib.sha256(f"{self.name}:{task_str}".encode("utf-8")).hexdigest()

    def get_statistics(self) -> Dict[str, Any]:
        total = self.stats["total_tasks"]
        success = self.stats["successful_tasks"]
        hits = self.stats["cache_hits"]
        misses = self.stats["cache_misses"]

        return {
            "agent": self.name,
            "total_tasks": total,
            "successful_tasks": success,
            "failed_tasks": self.stats["failed_tasks"],
            "success_rate": f"{(success / total * 100):.2f}%" if total else "0.00%",
            "total_tokens": self.stats["total_tokens"],
            "average_execution_time": f"{(self.stats['total_time'] / success):.2f}s" if success else "0.00s",
            "cache_hit_rate": f"{(hits / (hits + misses) * 100):.2f}%" if (hits + misses) else "0.00%",
        }

    def reset_statistics(self):
        for key in self.stats:
            self.stats[key] = 0
