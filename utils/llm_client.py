"""LLM 客户端封装：支持 mock / openai / anthropic"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional

from loguru import logger


@dataclass
class LLMResponse:
    content: str
    usage: Dict[str, Any]


class LLMClient:
    def __init__(self, config: Dict[str, Any]):
        self.config = config or {}
        self.provider = str(self.config.get("provider", "mock")).lower()
        self.api_key = self.config.get("api_key", "")
        self.model = self.config.get("model", "")
        self.max_tokens = int(self.config.get("max_tokens", 2000))
        self.temperature = float(self.config.get("temperature", 0.3))
        self.timeout = int(self.config.get("timeout", 60))

        self._openai = None
        self._anthropic = None

        if self.provider == "openai" and self.api_key:
            try:
                from openai import OpenAI
                self._openai = OpenAI(api_key=self.api_key)
            except Exception as exc:
                logger.warning(f"OpenAI 客户端初始化失败，将使用 mock：{exc}")
                self.provider = "mock"
        elif self.provider == "anthropic" and self.api_key:
            try:
                import anthropic
                self._anthropic = anthropic.Anthropic(api_key=self.api_key)
            except Exception as exc:
                logger.warning(f"Anthropic 客户端初始化失败，将使用 mock：{exc}")
                self.provider = "mock"

    def complete(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
    ) -> Dict[str, Any]:
        max_tokens = max_tokens or self.max_tokens
        temperature = temperature if temperature is not None else self.temperature

        if self.provider == "openai" and self._openai is not None:
            return self._complete_openai(prompt, system_prompt, max_tokens, temperature)
        if self.provider == "anthropic" and self._anthropic is not None:
            return self._complete_anthropic(prompt, system_prompt, max_tokens, temperature)
        return self._complete_mock(prompt, system_prompt, max_tokens, temperature)

    def _complete_openai(self, prompt: str, system_prompt: Optional[str], max_tokens: int, temperature: float) -> Dict[str, Any]:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        resp = self._openai.chat.completions.create(
            model=self.model or "gpt-4o-mini",
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
        )
        content = resp.choices[0].message.content or ""
        usage = getattr(resp, "usage", None)
        usage_dict = usage.model_dump() if usage else {}
        return {"content": content, "usage": usage_dict, "provider": "openai"}

    def _complete_anthropic(self, prompt: str, system_prompt: Optional[str], max_tokens: int, temperature: float) -> Dict[str, Any]:
        messages = [{"role": "user", "content": prompt}]
        resp = self._anthropic.messages.create(
            model=self.model or "claude-3-5-sonnet-latest",
            system=system_prompt or "",
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
        )
        content = "".join([block.text for block in resp.content if hasattr(block, "text")])
        usage = getattr(resp, "usage", None)
        usage_dict = usage.model_dump() if usage else {}
        return {"content": content, "usage": usage_dict, "provider": "anthropic"}

    def _complete_mock(self, prompt: str, system_prompt: Optional[str], max_tokens: int, temperature: float) -> Dict[str, Any]:
        text = (system_prompt or "") + "\n" + prompt
        # 一个稳定、可运行的 mock 输出
        content = (
            "【Mock LLM 响应】\n"
            "已接收提示词并完成基础分析。\n\n"
            f"输入长度: {len(text)}\n"
            f"最大输出: {max_tokens}\n"
            f"温度: {temperature}\n\n"
            "建议：根据当前任务，继续进行结构化处理、风险识别与结果汇总。"
        )
        return {
            "content": content[: max_tokens * 2],
            "usage": {
                "prompt_tokens": min(len(text) // 4 + 1, max_tokens),
                "completion_tokens": min(len(content) // 4 + 1, max_tokens),
                "total_tokens": min(len(text) // 4 + len(content) // 4 + 2, max_tokens * 2),
            },
            "provider": "mock",
        }
