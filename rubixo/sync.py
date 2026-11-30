import asyncio
import functools
import inspect
import threading

from rubixo import types
from rubixo.methods import Methods
from rubixo.rubino import Rubino
from rubixo.bot import BotClient
from rubixo.bot import models


def _get_or_create_loop() -> asyncio.AbstractEventLoop:
    try:
        return asyncio.get_running_loop()
    except RuntimeError:
        pass
    try:
        loop = asyncio.get_event_loop()
        if not loop.is_closed():
            return loop
    except RuntimeError:
        pass
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    return loop


def _graceful_interrupt_cleanup(loop: asyncio.AbstractEventLoop, instance) -> None:
    """Cleanly stop BotClient/Client sessions and cancel pending tasks on Ctrl+C."""
    try:
        stop_fn = getattr(instance, "stop", None)
        if callable(stop_fn):
            res = stop_fn()
            if inspect.iscoroutine(res):
                loop.run_until_complete(res)
    except Exception:
        pass

    try:
        pending = [t for t in asyncio.all_tasks(loop) if not t.done()]
        for task in pending:
            task.cancel()
        if pending:
            loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
    except Exception:
        pass


def async_to_sync(obj, name):
    """Wrap an asynchronous function or async generator method for dual sync/async usage."""
    function = getattr(obj, name)
    main_loop = _get_or_create_loop()

    def async_to_sync_gen(agen, loop, is_main_thread):
        async def anext(agen):
            try:
                return await agen.__anext__(), False
            except StopAsyncIteration:
                return None, True

        while True:
            if is_main_thread:
                item, done = loop.run_until_complete(anext(agen))
            else:
                item, done = asyncio.run_coroutine_threadsafe(
                    anext(agen), loop
                ).result()

            if done:
                break

            yield item

    @functools.wraps(function)
    def async_to_sync_wrap(*args, **kwargs):
        coroutine = function(*args, **kwargs)
        loop = _get_or_create_loop()

        if (
            threading.current_thread() is threading.main_thread()
            or not main_loop.is_running()
        ):
            if loop.is_running():
                return coroutine
            else:
                if inspect.iscoroutine(coroutine):
                    try:
                        return loop.run_until_complete(coroutine)
                    except KeyboardInterrupt:
                        instance = args[0] if args else None
                        _graceful_interrupt_cleanup(loop, instance)
                        return None

                if inspect.isasyncgen(coroutine):
                    return async_to_sync_gen(coroutine, loop, True)
        else:
            if inspect.iscoroutine(coroutine):
                if loop.is_running():

                    async def coro_wrapper():
                        return await asyncio.wrap_future(
                            asyncio.run_coroutine_threadsafe(coroutine, main_loop)
                        )

                    return coro_wrapper()
                else:
                    return asyncio.run_coroutine_threadsafe(
                        coroutine, main_loop
                    ).result()

            if inspect.isasyncgen(coroutine):
                if loop.is_running():
                    return coroutine
                else:
                    return async_to_sync_gen(coroutine, loop, False)

    setattr(obj, name, async_to_sync_wrap)


def wrap_methods(source):
    """Wrap asynchronous methods in a class to make them synchronous."""
    for name in dir(source):
        method = getattr(source, name)

        if not name.startswith("_") and (
            inspect.iscoroutinefunction(method) or inspect.isasyncgenfunction(method)
        ):
            async_to_sync(source, name)


def wrap_types_methods():
    for class_name in dir(types):
        cls = getattr(types, class_name)
        if inspect.isclass(cls):
            wrap_methods(cls)


def wrap_models_methods():
    for class_name in dir(models):
        cls = getattr(models, class_name)
        if inspect.isclass(cls):
            wrap_methods(cls)


wrap_methods(Methods)
wrap_methods(BotClient)
wrap_methods(Rubino)
wrap_types_methods()
wrap_models_methods()
