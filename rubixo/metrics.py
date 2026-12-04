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

    def reset(self) -> None:
        """Reset all counters and latency gauges while refreshing start time."""
        self.started_at = time.time()
        self.updates_received = 0
        self.updates_handled = 0
        self.updates_failed = 0
        self.api_requests = 0
        self.api_errors = 0
        self.api_retries = 0
        self.total_latency_ms = 0.0
        self.max_latency_ms = 0.0
        self.per_method.clear()

    @property
    def avg_latency_ms(self) -> float:
        return round(self.total_latency_ms / self.api_requests, 2) if self.api_requests else 0.0

    @property
    def uptime_seconds(self) -> float:
        return round(max(0.0, time.time() - self.started_at), 2)

    def snapshot(self) -> Dict[str, Any]:
        return {
            "uptime_seconds": self.uptime_seconds,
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

    def to_prometheus(self, prefix: str = "rubixo") -> str:
        """Render metrics in standard Prometheus text exposition format (0.0.4)."""
        snap = self.snapshot()
        lines = [
            f"# HELP {prefix}_uptime_seconds Process uptime in seconds.",
            f"# TYPE {prefix}_uptime_seconds gauge",
            f"{prefix}_uptime_seconds {snap['uptime_seconds']}",
            f"# HELP {prefix}_updates_received_total Total updates received.",
            f"# TYPE {prefix}_updates_received_total counter",
            f"{prefix}_updates_received_total {snap['updates_received']}",
            f"# HELP {prefix}_updates_handled_total Total updates successfully handled.",
            f"# TYPE {prefix}_updates_handled_total counter",
            f"{prefix}_updates_handled_total {snap['updates_handled']}",
            f"# HELP {prefix}_updates_failed_total Total updates that raised an exception.",
            f"# TYPE {prefix}_updates_failed_total counter",
            f"{prefix}_updates_failed_total {snap['updates_failed']}",
            f"# HELP {prefix}_api_requests_total Total Bot API HTTP requests.",
            f"# TYPE {prefix}_api_requests_total counter",
            f"{prefix}_api_requests_total {snap['api_requests']}",
            f"# HELP {prefix}_api_errors_total Total failed Bot API HTTP requests.",
            f"# TYPE {prefix}_api_errors_total counter",
            f"{prefix}_api_errors_total {snap['api_errors']}",
            f"# HELP {prefix}_api_retries_total Total retried Bot API HTTP requests.",
            f"# TYPE {prefix}_api_retries_total counter",
            f"{prefix}_api_retries_total {snap['api_retries']}",
            f"# HELP {prefix}_api_latency_avg_ms Average Bot API request latency in ms.",
            f"# TYPE {prefix}_api_latency_avg_ms gauge",
            f"{prefix}_api_latency_avg_ms {snap['avg_latency_ms']}",
            f"# HELP {prefix}_api_latency_max_ms Maximum Bot API request latency in ms.",
            f"# TYPE {prefix}_api_latency_max_ms gauge",
            f"{prefix}_api_latency_max_ms {snap['max_latency_ms']}",
        ]
        for method_name, count in sorted(self.per_method.items()):
            safe_m = str(method_name).replace("\\", "\\\\").replace("\"", "\\\"")
            lines.append(f'{prefix}_api_method_requests_total{{method="{safe_m}"}} {count}')
        return "\n".join(lines) + "\n"


__all__ = ["MetricsRegistry"]
