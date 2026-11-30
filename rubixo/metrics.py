"""Lightweight in-process observability metrics for Rubixo bots and clients."""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Dict


@dataclass
class MetricsRegistry:
    """Tracks request counts, update throughput, errors, retries, and latency."""

    started_at: float = field(default_factory=time.time)
    updates_received: int = 0
    updates_handled: int = 0
    updates_failed: int = 0
    api_requests: int = 0
    api_errors: int = 0
    api_retries: int = 0
    total_latency_ms: float = 0.0
    max_latency_ms: float = 0.0
    per_method: Dict[str, int] = field(default_factory=dict)

    def record_request(self, method: str, latency_ms: float, *, ok: bool = True) -> None:
        self.api_requests += 1
        self.total_latency_ms += latency_ms
        if latency_ms > self.max_latency_ms:
            self.max_latency_ms = latency_ms
        self.per_method[method] = self.per_method.get(method, 0) + 1
        if not ok:
            self.api_errors += 1

    def record_retry(self) -> None:
        self.api_retries += 1

    def record_update(self, *, handled: bool = True, failed: bool = False) -> None:
        self.updates_received += 1
        if handled:
            self.updates_handled += 1
        if failed:
            self.updates_failed += 1

    @property
    def avg_latency_ms(self) -> float:
        return round(self.total_latency_ms / self.api_requests, 2) if self.api_requests else 0.0

    def snapshot(self) -> Dict[str, Any]:
        return {
            "uptime_seconds": round(time.time() - self.started_at, 2),
            "updates_received": self.updates_received,
            "updates_handled": self.updates_handled,
            "updates_failed": self.updates_failed,
            "api_requests": self.api_requests,
            "api_errors": self.api_errors,
            "api_retries": self.api_retries,
            "avg_latency_ms": self.avg_latency_ms,
            "max_latency_ms": round(self.max_latency_ms, 2),
            "per_method": dict(self.per_method),
        }


__all__ = ["MetricsRegistry"]
