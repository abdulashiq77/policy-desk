"""Thread-safe in-memory TTL + LRU cache for answered policy queries."""

import hashlib
import json
import threading
import time
from collections import OrderedDict
from collections.abc import Callable
from typing import Any


def cache_key(*parts: object) -> str:
    """Hash heterogeneous key parts (tenant, rights, question, version, prompt, model)."""
    return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()


class TTLCache:
    """Bounded thread-safe cache that expires entries after `ttl_seconds`."""

    def __init__(
        self,
        ttl_seconds: float,
        max_items: int = 1000,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.ttl = ttl_seconds
        self.max_items = max_items
        self.clock = clock
        self._items: OrderedDict[str, tuple[float, Any]] = OrderedDict()
        self._lock = threading.Lock()

    def get(self, key: str) -> Any | None:
        with self._lock:
            entry = self._items.get(key)
            if entry is None or entry[0] <= self.clock():
                self._items.pop(key, None)
                return None
            self._items.move_to_end(key)
            return entry[1]

    def put(self, key: str, value: Any) -> None:
        with self._lock:
            self._items[key] = (self.clock() + self.ttl, value)
            self._items.move_to_end(key)
            while len(self._items) > self.max_items:
                self._items.popitem(last=False)

    def clear(self) -> None:
        with self._lock:
            self._items.clear()
