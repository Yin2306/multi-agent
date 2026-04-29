"""分析报告 Agent"""

from __future__ import annotations

from datetime import datetime
from statistics import mean
from typing import Any, Dict, List, Optional

from .base_agent import BaseAgent


class AnalyticsAgent(BaseAgent):
    def __init__(self, name: str, config: Dict[str, Any], llm_client: Any, cache_manager: Optional[Any] = None):
        super().__init__(name, config, llm_client, cache_manager)
        self.report_frequency = config.get("report_frequency", "daily")
        self.data_retention_days = config.get("data_retention_days", 90)
        self.trend_analysis = config.get("trend_analysis", True)

    def get_system_prompt(self) -> str:
        return (
            "你是数据分析专家。请从多 Agent 结果中提炼趋势、风险、亮点和建议，输出简洁中文分析报告。"
        )

    def process(self, task: Dict[str, Any]) -> Dict[str, Any]:
        action = task.get("action") or task.get("type", "analytics_report")
        data = task.get("data", task)

        if action in {"analytics_report", "report"}:
            return self._build_report(data)
        if action in {"trend", "trend_analysis"}:
            return self._trend_analysis(data)
        return {"success": False, "error": f"未知操作: {action}"}

    def _build_report(self, data: Dict[str, Any]) -> Dict[str, Any]:
        sources = data.get("sources", {})
        metrics = self._extract_metrics(sources)

        prompt = (
            "请根据以下聚合指标生成中文管理报告，包含：概览、风险、建议、下一步行动。\n"
            f"指标：{metrics}"
        )
        try:
            resp = self.call_llm(prompt, max_tokens=1200)
            content = resp.get("content", "")
        except Exception:
            content = self._fallback_report(metrics)

        return {
            "success": True,
            "report_type": self.report_frequency,
            "generated_at": datetime.now().isoformat(),
            "metrics": metrics,
            "content": content,
        }

    def _extract_metrics(self, sources: Dict[str, Any]) -> Dict[str, Any]:
        metrics = {
            "source_count": len(sources),
            "success_count": 0,
            "failure_count": 0,
            "average_execution_time": 0.0,
            "issue_total": 0,
        }

        exec_times: List[float] = []
        for item in sources.values():
            if not isinstance(item, dict):
                continue
            if item.get("success"):
                metrics["success_count"] += 1
            else:
                metrics["failure_count"] += 1
            metrics["issue_total"] += int(item.get("issue_count", 0) or 0)
            if "execution_time" in item:
                try:
                    exec_times.append(float(item["execution_time"]))
                except Exception:
                    pass

        metrics["average_execution_time"] = round(mean(exec_times), 4) if exec_times else 0.0
        return metrics

    def _fallback_report(self, metrics: Dict[str, Any]) -> str:
        return (
            f"系统共接收 {metrics['source_count']} 个数据源，"
            f"成功 {metrics['success_count']} 个，失败 {metrics['failure_count']} 个。"
            f"平均执行耗时 {metrics['average_execution_time']} 秒。"
            "建议继续优化高风险 Agent 的稳定性与结果结构化输出。"
        )

    def _trend_analysis(self, data: Dict[str, Any]) -> Dict[str, Any]:
        series = data.get("series", [])
        if not series:
            return {"success": False, "error": "缺少趋势序列"}

        values = [float(x) for x in series]
        delta = values[-1] - values[0]
        direction = "up" if delta > 0 else "down" if delta < 0 else "flat"
        return {
            "success": True,
            "direction": direction,
            "delta": round(delta, 4),
            "points": len(values),
            "average": round(mean(values), 4),
        }
