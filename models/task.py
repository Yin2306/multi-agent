"""任务模型"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class Task(BaseModel):
    id: Optional[str] = None
    type: str = Field(default="unknown")
    action: Optional[str] = None
    data: Dict[str, Any] = Field(default_factory=dict)
    tags: List[str] = Field(default_factory=list)
