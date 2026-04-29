"""轻量缓存"""

from __future__ import annotations

import json
import time
from typing import Any, Dict, Optional


class CacheManager:
    def __init__(self, config: Dict[str, Any]):
        self.enable_cache = config.get("optimization", {}).get("enable_cache", True)
        self.backend = config.get("optimization", {}).get("cache_backend", "memory")
        self._memory: Dict[str, Dict[str, Any]] = {}

    def get(self, key: str) -> Optional[Any]:
        if not self.enable_cache:
            return None
        item = self._memory.get(key)
        if not item:
            return None
        if item["expire_at"] < time.time():
            self._memory.pop(key, None)
            return None
        return json.loads(item["value"])

    def set(self, key: str, value: Any, ttl: int = 3600):
        if not self.enable_cache:
            return
        self._memory[key] = {
            "value": json.dumps(value, ensure_ascii=False, default=str),
            "expire_at": time.time() + ttl,
        }

    def clear(self):
        self._memory.clear()
