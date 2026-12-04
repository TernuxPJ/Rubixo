"""Health-check helper for Rubixo production bots and webhooks."""
from __future__ import annotations

import time
from typing import Any, Dict, Optional


def _count_handlers(bot: Any) -> int:
    raw = getattr(bot, "handlers", None)
    if raw is None:
        raw = getattr(bot, "_handlers", None)
    if isinstance(raw, dict):
        total = 0
        for bucket in raw.values():
            total += len(bucket) if hasattr(bucket, "__len__") else 1
        return total
    if hasattr(raw, "__len__"):
        return len(raw)
    return 0


def health_snapshot(bot: Any, *, extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Return a JSON-serializable health summary for a BotClient or Client."""
    metrics = getattr(bot, "metrics", None)
    running = bool(getattr(bot, "running", getattr(bot, "_running", False)))
    snap: Dict[str, Any] = {
        "status": "ok",
        "timestamp": int(time.time()),
        "running": running,
        "handlers": _count_handlers(bot),
        "webhook_secret_configured": bool(getattr(bot, "_webhook_secret", None)),
    }
    if metrics is not None and hasattr(metrics, "snapshot"):
        snap["metrics"] = metrics.snapshot()
    if extra:
        snap.update(extra)
    return snap


__all__ = ["health_snapshot"]
