"""Modular nested Router for Rubixo BotClient."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, List, Set, Tuple

from . import filters as bot_filters


@dataclass
class _RouteEntry:
    handler: Callable
    filters: Tuple[Any, ...]


class Router:
    """Group handlers, middlewares, and error handlers into reusable modular routers.

    Example:
        admin = Router("admin")

        @admin.command("ban")
        async def ban_user(bot, update):
            ...

        bot.include_router(admin)
    """

    def __init__(self, name: str = "default") -> None:
        self.name = name
        self._routes: List[_RouteEntry] = []
        self._middlewares: List[Callable] = []
        self._error_handlers: List[Callable] = []
        self._children: List["Router"] = []

    def on_update(self, *filters: Any) -> Callable:
        def decorator(func: Callable) -> Callable:
            self._routes.append(_RouteEntry(handler=func, filters=filters))
            return func
        return decorator

    def command(self, *names: str) -> Callable:
        """Shorthand decorator for ``@router.on_update(filters.command(*names))``."""
        if not names:
            raise ValueError("Router.command() requires at least one command name")
        return self.on_update(bot_filters.command(*names))

    def middleware(self) -> Callable:
        def decorator(func: Callable) -> Callable:
            self._middlewares.append(func)
            return func
        return decorator

    def on_error(self) -> Callable:
        def decorator(func: Callable) -> Callable:
            self._error_handlers.append(func)
            return func
        return decorator

    def _contains(self, target: "Router", visited: Set[int]) -> bool:
        if id(self) in visited:
            return False
        visited.add(id(self))
        if self is target:
            return True
        return any(child._contains(target, visited) for child in self._children)

    def include_router(self, child: "Router") -> "Router":
        if child is self or child._contains(self, set()):
            raise ValueError("Circular router inclusion detected")
        if child not in self._children:
            self._children.append(child)
        return self

    def iter_routes(self) -> List[_RouteEntry]:
        collected = list(self._routes)
        for child in self._children:
            collected.extend(child.iter_routes())
        return collected

    def iter_middlewares(self) -> List[Callable]:
        collected = list(self._middlewares)
        for child in self._children:
            collected.extend(child.iter_middlewares())
        return collected

    def iter_error_handlers(self) -> List[Callable]:
        collected = list(self._error_handlers)
        for child in self._children:
            collected.extend(child.iter_error_handlers())
        return collected


__all__ = ["Router"]
