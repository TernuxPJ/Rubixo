"""Health-check helper for Rubixo production bots and webhooks."""
from __future__ import annotations

import time
from typing import Any, Dict, Optional


def health_snapshot(bot: Any, *, extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Return a JSON-serializable health summary for a BotClient or Client."""
    metrics = getattr(bot, "metrics", None)
    snap: Dict[str, Any] = {
        "status": "ok",
        "timestamp": int(time.time()),
        "running": bool(getattr(bot, "_running", False)),
        "handlers": len(getattr(bot, "_handlers", {}) or {}),
    }
    if metrics is not None and hasattr(metrics, "snapshot"):
        snap["metrics"] = metrics.snapshot()
    if extra:
        snap.update(extra)
    return snap


__all__ = ["health_snapshot"]
