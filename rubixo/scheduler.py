"""Built-in lightweight async task Scheduler for Rubixo bots and clients."""
from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from typing import Any, Callable, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class ScheduledJob:
    func: Callable
    interval_seconds: float
    once: bool = False
    name: str = ""
    task: Optional[asyncio.Task] = None


class Scheduler:
    """Run recurring or delayed async/sync jobs alongside your Rubika bot.

    Example:
        scheduler = Scheduler()

        @scheduler.every(minutes=5)
        async def heartbeat():
            await bot.send_message(ADMIN_ID, "Bot is healthy")

        await scheduler.start()
    """

    def __init__(self) -> None:
        self._jobs: List[ScheduledJob] = []
        self._running = False

    def every(
        self,
        *,
        seconds: float = 0.0,
        minutes: float = 0.0,
        hours: float = 0.0,
        name: Optional[str] = None,
    ) -> Callable:
        total = float(seconds) + float(minutes) * 60.0 + float(hours) * 3600.0
        if total <= 0:
            raise ValueError("Scheduler.every() requires a positive interval")

        def decorator(func: Callable) -> Callable:
            self._jobs.append(
                ScheduledJob(
                    func=func,
                    interval_seconds=total,
                    once=False,
                    name=name or getattr(func, "__name__", "job"),
                )
            )
            return func

        return decorator

    def once(self, *, delay_seconds: float, name: Optional[str] = None) -> Callable:
        if delay_seconds < 0:
            raise ValueError("delay_seconds must be >= 0")

        def decorator(func: Callable) -> Callable:
            self._jobs.append(
                ScheduledJob(
                    func=func,
                    interval_seconds=float(delay_seconds),
                    once=True,
                    name=name or getattr(func, "__name__", "once_job"),
                )
            )
            return func

        return decorator

    @property
    def jobs(self) -> List[ScheduledJob]:
        return list(self._jobs)

    async def _run_job(self, job: ScheduledJob) -> None:
        while self._running:
            await asyncio.sleep(job.interval_seconds)
            if not self._running:
                break
            try:
                res = job.func()
                if asyncio.iscoroutine(res):
                    await res
            except asyncio.CancelledError:
                raise
            except Exception:
                logger.exception("Error inside scheduled job %s", job.name)
            if job.once:
                break

    async def start(self) -> None:
        if self._running:
            return
        self._running = True
        for job in self._jobs:
            job.task = asyncio.create_task(self._run_job(job))

    async def stop(self) -> None:
        self._running = False
        for job in self._jobs:
            if job.task and not job.task.done():
                job.task.cancel()
                try:
                    await job.task
                except asyncio.CancelledError:
                    pass
            job.task = None


__all__ = ["Scheduler", "ScheduledJob"]
