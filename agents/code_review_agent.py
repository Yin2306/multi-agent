"""代码审查 Agent"""

from __future__ import annotations

import ast
import re
from typing import Any, Dict, List, Optional

from loguru import logger

from .base_agent import BaseAgent


class CodeReviewAgent(BaseAgent):
    """基于 AST、模式匹配和 LLM 的代码审查 Agent"""

    def get_system_prompt(self) -> str:
        return (
            "你是专业的代码审查专家。请检查代码质量、潜在 bug、安全风险、性能问题与可维护性，"
            "并给出分级建议。输出尽量结构化，便于机器读取。"
        )

    def process(self, task: Dict[str, Any]) -> Dict[str, Any]:
        data = task.get("data", {})
        files = data.get("files", {})

        if not files:
            return {"success": False, "error": "未提供代码文件"}

        issues: List[Dict[str, Any]] = []
        file_reports: List[Dict[str, Any]] = []

        for file_name, content in files.items():
            report = self._review_single_file(file_name, content)
            file_reports.append(report)
            issues.extend(report["issues"])

        llm_summary = self._llm_summary(files, issues)

        return {
            "success": True,
            "summary": llm_summary,
            "files": file_reports,
            "issue_count": len(issues),
            "severity_counts": self._count_severity(issues),
        }

    def _review_single_file(self, file_name: str, content: str) -> Dict[str, Any]:
        issues: List[Dict[str, Any]] = []
        language = self._guess_language(file_name)

        if language == "python":
            issues.extend(self._python_static_checks(file_name, content))
        else:
            issues.extend(self._generic_checks(file_name, content))

        return {
            "file": file_name,
            "language": language,
            "issues": issues,
            "metrics": self._metrics_for_content(content),
        }

    def _python_static_checks(self, file_name: str, content: str) -> List[Dict[str, Any]]:
        issues: List[Dict[str, Any]] = []

        try:
            tree = ast.parse(content)
        except SyntaxError as exc:
            return [{
                "type": "syntax_error",
                "severity": "critical",
                "file": file_name,
                "message": f"语法错误: {exc.msg}",
                "line": exc.lineno or 0,
            }]

        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                if node.func.id in {"eval", "exec"}:
                    issues.append({
                        "type": "security",
                        "severity": "high",
                        "file": file_name,
                        "message": f"检测到高风险调用 {node.func.id}()",
                        "line": getattr(node, "lineno", 0),
                    })

            if isinstance(node, ast.FunctionDef):
                if len(node.body) > 40:
                    issues.append({
                        "type": "maintainability",
                        "severity": "medium",
                        "file": file_name,
                        "message": f"函数 {node.name} 过长，建议拆分",
                        "line": node.lineno,
                    })

        if re.search(r"password\s*=\s*['\"].+['\"]", content, re.I):
            issues.append({
                "type": "security",
                "severity": "critical",
                "file": file_name,
                "message": "疑似硬编码密码",
                "line": 0,
            })

        if "TODO" in content:
            issues.append({
                "type": "quality",
                "severity": "low",
                "file": file_name,
                "message": "存在 TODO 标记，建议尽快处理",
                "line": 0,
            })

        return issues

    def _generic_checks(self, file_name: str, content: str) -> List[Dict[str, Any]]:
        issues: List[Dict[str, Any]] = []
        if len(content) > 5000:
            issues.append({
                "type": "performance",
                "severity": "low",
                "file": file_name,
                "message": "文件较大，建议拆分",
                "line": 0,
            })
        return issues

    def _metrics_for_content(self, content: str) -> Dict[str, Any]:
        lines = content.splitlines()
        return {
            "lines": len(lines),
            "chars": len(content),
            "avg_line_length": round(len(content) / max(len(lines), 1), 2),
        }

    def _llm_summary(self, files: Dict[str, str], issues: List[Dict[str, Any]]) -> Dict[str, Any]:
        prompt = (
            "请基于以下代码审查结果，生成中文总结。"
            f"\n文件数: {len(files)}"
            f"\n问题数: {len(issues)}"
            f"\n问题列表: {issues[:10]}"
            "\n输出格式：概览、主要风险、优化建议。"
        )
        try:
            resp = self.call_llm(prompt, max_tokens=700)
            return {"llm_summary": resp.get("content", ""), "raw": resp}
        except Exception as exc:
            logger.warning(f"LLM 总结失败，返回规则化摘要: {exc}")
            return {
                "llm_summary": f"共检查 {len(files)} 个文件，发现 {len(issues)} 个问题。",
            }

    def _guess_language(self, file_name: str) -> str:
        lower = file_name.lower()
        if lower.endswith(".py"):
            return "python"
        if lower.endswith((".js", ".ts", ".jsx", ".tsx")):
            return "javascript"
        return "text"

    def _count_severity(self, issues: List[Dict[str, Any]]) -> Dict[str, int]:
        counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}
        for item in issues:
            sev = item.get("severity", "low")
            counts[sev] = counts.get(sev, 0) + 1
        return counts
