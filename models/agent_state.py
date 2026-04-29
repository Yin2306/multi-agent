"""Agent 状态模型"""

from __future__ import annotations

from typing import Any, Dict
from pydantic import BaseModel, Field


class AgentState(BaseModel):
    name: str
    status: str = "idle"
    stats: Dict[str, Any] = Field(default_factory=dict)
