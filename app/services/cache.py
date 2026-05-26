from typing import Any


class ScopedMemoryCache:
    def __init__(self) -> None:
        self._values: dict[str, Any] = {}

    def get(self, key: str) -> Any | None:
        return self._values.get(key)

    def set(self, key: str, value: Any) -> None:
        self._values[key] = value

    def delete(self, key: str) -> None:
        self._values.pop(key, None)

    def clear(self) -> None:
        self._values.clear()


def make_cache_key(namespace: str, *, team_id: int, tenant_id: int | None = None) -> str:
    return namespace


cache = ScopedMemoryCache()
