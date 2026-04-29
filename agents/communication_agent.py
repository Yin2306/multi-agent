"""通讯协调 Agent"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from loguru import logger

from .base_agent import BaseAgent


class CommunicationAgent(BaseAgent):
    def __init__(self, name: str, config: Dict[str, Any], llm_client: Any, cache_manager: Optional[Any] = None):
        super().__init__(name, config, llm_client, cache_manager)
        self.aggregation_interval = config.get("aggregation_interval", 30)
        self.channels = config.get("channels", ["email"])
        self.smart_summary = config.get("smart_summary", True)
        self.message_queue: List[Dict[str, Any]] = []

    def get_system_prompt(self) -> str:
        return (
            "你是沟通协调专家。请将多来源信息进行聚合、摘要、分发，并突出重点、风险和行动项。"
        )

    def process(self, task: Dict[str, Any]) -> Dict[str, Any]:
        action = task.get("action") or task.get("type", "summarize")
        data = task.get("data", task)

        if action in {"aggregate", "communication_aggregate"}:
            return self._aggregate_messages(data)
        if action in {"notify", "communication_notify"}:
            return self._send_notification(data)
        if action in {"summarize", "communication_summary"}:
            return self._generate_summary(data)
        if action in {"report", "communication_report"}:
            return self._generate_report(data)
        return {"success": False, "error": f"未知操作: {action}"}

    def _aggregate_messages(self, data: Dict[str, Any]) -> Dict[str, Any]:
        messages = data.get("messages", [])
        if not messages:
            return {"success": True, "aggregated_count": 0, "groups": 0, "summaries": []}

        grouped: Dict[str, List[Dict[str, Any]]] = {}
        for msg in messages:
            source = msg.get("source", "unknown")
            msg_type = msg.get("type", "general")
            grouped.setdefault(f"{source}:{msg_type}", []).append(msg)

        summaries = []
        for key, group in grouped.items():
            source, msg_type = key.split(":", 1)
            summaries.append(self._summarize_group(group, source, msg_type))

        return {
            "success": True,
            "aggregated_count": len(messages),
            "groups": len(grouped),
            "summaries": summaries,
        }

    def _summarize_group(self, messages: List[Dict[str, Any]], source: str, msg_type: str) -> Dict[str, Any]:
        if not self.smart_summary or len(messages) <= 2:
            return {"source": source, "type": msg_type, "count": len(messages), "messages": messages}

        joined = "\n".join(
            f"- {m.get('title', 'Untitled')}: {m.get('content', '')[:120]}" for m in messages
        )
        prompt = f"请为以下来自 {source} 的 {len(messages)} 条 {msg_type} 消息生成 1-3 句中文摘要：\n{joined}"
        try:
            resp = self.call_llm(prompt, max_tokens=250)
            return {
                "source": source,
                "type": msg_type,
                "count": len(messages),
                "summary": resp.get("content", ""),
                "sample_messages": messages[:3],
            }
        except Exception as exc:
            logger.warning(f"摘要生成失败: {exc}")
            return {"source": source, "type": msg_type, "count": len(messages), "messages": messages}

    def _send_notification(self, data: Dict[str, Any]) -> Dict[str, Any]:
        recipient = data.get("recipient", "team")
        message = data.get("message", "")
        priority = data.get("priority", "normal")
        channels = data.get("channels", self.channels)

        if priority == "urgent":
            channels = ["slack", "email"]
        elif priority == "low":
            channels = ["email"]

        notifications = []
        for channel in channels:
            notifications.append({
                "channel": channel,
                "recipient": recipient,
                "message": message,
                "priority": priority,
                "sent_at": datetime.now().isoformat(),
                "status": "sent",
            })

        return {"success": True, "notifications": notifications}

    def _generate_summary(self, data: Dict[str, Any]) -> Dict[str, Any]:
        content = data.get("content", "")
        max_length = int(data.get("max_length", 200))
        if not content:
            return {"success": False, "error": "内容为空"}

        if len(content) <= max_length:
            return {
                "success": True,
                "original_length": len(content),
                "summary": content,
                "compression_ratio": "1.00",
            }

        prompt = f"请将以下内容压缩为不超过 {max_length} 字的中文摘要：\n{content}"
        try:
            resp = self.call_llm(prompt, max_tokens=300)
            summary = resp.get("content", "").strip()
            return {
                "success": True,
                "original_length": len(content),
                "summary_length": len(summary),
                "summary": summary,
                "compression_ratio": f"{len(summary) / len(content):.2f}",
            }
        except Exception as exc:
            logger.warning(f"摘要生成失败，返回截断文本: {exc}")
            summary = content[:max_length]
            return {
                "success": True,
                "original_length": len(content),
                "summary_length": len(summary),
                "summary": summary,
                "compression_ratio": f"{len(summary) / len(content):.2f}",
            }

    def _generate_report(self, data: Dict[str, Any]) -> Dict[str, Any]:
        report_type = data.get("report_type", "daily")
        data_sources = data.get("data_sources", [])
        if not data_sources:
            return {"success": False, "error": "没有数据源"}

        sections = []
        for source in data_sources:
            name = source.get("name", "unknown")
            payload = source.get("data", {})
            sections.append(f"## {name}\n{payload}")

        prompt = f"请基于以下数据生成 {report_type} 报告：\n" + "\n\n".join(sections)
        try:
            resp = self.call_llm(prompt, max_tokens=1200)
            return {
                "success": True,
                "report_type": report_type,
                "generated_at": datetime.now().isoformat(),
                "data_sources_count": len(data_sources),
                "content": resp.get("content", ""),
            }
        except Exception as exc:
            logger.warning(f"报告生成失败，返回基础文本: {exc}")
            return {
                "success": True,
                "report_type": report_type,
                "generated_at": datetime.now().isoformat(),
                "data_sources_count": len(data_sources),
                "content": "报告生成失败，但已收集到数据源。",
            }
