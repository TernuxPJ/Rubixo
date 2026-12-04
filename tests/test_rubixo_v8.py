"""Offline test suite for Rubixo v1.2.0 new modules and demo bots (zero network)."""
import asyncio
import importlib.util
import py_compile
import sys
import tempfile
import types
from pathlib import Path


def _stub_missing(name: str, attrs: dict | None = None) -> None:
    try:
        if importlib.util.find_spec(name) is not None:
            return
    except (ModuleNotFoundError, ValueError):
        pass
    if False:
        return
    parts = name.split(".")
    for i in range(1, len(parts) + 1):
        mod_name = ".".join(parts[:i])
        if mod_name not in sys.modules:
            m = types.ModuleType(mod_name)
            m.__path__ = []
            sys.modules[mod_name] = m
            if i > 1:
                setattr(sys.modules[".".join(parts[:i-1])], parts[i-1], m)
    if attrs:
        for k, v in attrs.items():
            setattr(sys.modules[name], k, v)


for _m, _a in [
    ("Crypto", {}),
    ("Crypto.Cipher", {"AES": object, "PKCS1_OAEP": object}),
    ("Crypto.PublicKey", {"RSA": object}),
    ("Crypto.Signature", {"pkcs1_15": object}),
    ("Crypto.Hash", {"SHA256": object}),
    ("Crypto.Util", {}),
    ("Crypto.Util.Padding", {"pad": lambda x, y: x, "unpad": lambda x, y: x}),
    ("aiohttp", {"ClientSession": object, "TCPConnector": object, "ClientTimeout": object, "FormData": object, "ClientError": Exception}),
    ("aiohttp.client_exceptions", {"ClientError": Exception, "ClientConnectorError": Exception, "ClientResponseError": Exception, "ContentTypeError": Exception, "ServerDisconnectedError": Exception, "ServerTimeoutError": Exception}),
    ("aiohttp.web", {"Request": object, "Response": object, "Application": object, "json_response": lambda x: x, "run_app": lambda *a, **k: None}),
    ("aiofiles", {"open": open}),
    ("markdownify", {"markdownify": lambda x, **k: x}),
    ("mutagen", {"File": lambda *a, **k: None}),
]:
    _stub_missing(_m, _a)


import rubixo
from rubixo import (
    BotClient,
    ButtonBuilder,
    FSMContext,
    JSONFileStorage,
    Keyboard,
    MemoryStorage,
    MessageBuilder,
    MetricsRegistry,
    Router,
    SQLiteStorage,
    Scheduler,
    State,
    StatesGroup,
    TTLMemoryStorage,
    health_snapshot,
)
from rubixo.testing import FakeBot, make_message
from rubixo.utils import CHANNEL_LINK_PATTERN


class CheckoutStates(StatesGroup):
    product = State()
    confirm = State()


def test_exports_cli_and_links():
    from rubixo.__main__ import scaffold_project
    from rubixo.bot import filters as bot_filters
    assert rubixo.__version__ == "1.3.0"
    assert bot_filters.command is bot_filters.commands
    assert CHANNEL_LINK_PATTERN.match("https://rubika.ir/joinc/AbC123")
    assert not CHANNEL_LINK_PATTERN.match("https://rubika.ir/joing/AbC123")
    with tempfile.TemporaryDirectory() as td:
        proj = scaffold_project("sample_bot", Path(td))
        assert (proj / "bot.py").exists()
        py_compile.compile(str(proj / "bot.py"), doraise=True)


def test_builders_and_payment_validation():
    kb = (
        Keyboard()
        .row(
            ButtonBuilder.simple("b1", "OK"),
            ButtonBuilder.link("b2", "Docs", "https://ternuxpj.github.io/Rubixo/"),
        )
        .row(
            ButtonBuilder.number_picker("b3", "Qty", 1, 10, default_value=2),
            ButtonBuilder.calendar("b4", "Date"),
            ButtonBuilder.barcode("b5", "Scan"),
        )
        .build()
    )
    assert len(kb.rows) == 2
    assert len(kb.rows[0].buttons) == 2
    assert len(kb.rows[1].buttons) == 3

    try:
        ButtonBuilder.payment("p1", "Pay", "")
        raise AssertionError("Expected ValueError for empty payment_id")
    except ValueError:
        pass

    msg = MessageBuilder().bold("Hello").text(" ").code("Rubixo").inline_keypad(kb)
    kwargs = msg.to_kwargs("chat_1")
    assert kwargs["chat_id"] == "chat_1"
    assert "**Hello** `Rubixo`" == kwargs["text"]
    assert kwargs["inline_keypad"] is kb
    # Verify chat_keypad auto-sets chat_keypad_type="New"
    ck = MessageBuilder().text("Pick").chat_keypad(kb).to_kwargs("chat_1")
    assert ck["chat_keypad_type"].value == "New"
    payload = {"chat_id": "c1", "text": "hi"}
    BotClient._apply_keypads(payload, chat_keypad=kb)
    assert payload["chat_keypad_type"] == "New"
    assert "chat_keypad" in payload
    # Ensure None optional fields were stripped cleanly
    first_btn = payload["chat_keypad"]["rows"][0]["buttons"][0]
    assert "button_calendar" not in first_btn
    # Verify remove_chat_keypad sets Remove without chat_keypad
    rk = MessageBuilder().text("Done").remove_chat_keypad().to_kwargs("chat_1")
    assert rk["chat_keypad_type"].value == "Remove"
    assert "chat_keypad" not in rk


async def _test_fsm_storages():
    with tempfile.TemporaryDirectory() as td:
        storages = [
            MemoryStorage(),
            TTLMemoryStorage(ttl_seconds=60),
            JSONFileStorage(Path(td) / "fsm.json"),
            SQLiteStorage(Path(td) / "fsm.sqlite3"),
        ]
        for st in storages:
            ctx = FSMContext(st, "c1", "u1")
            await ctx.set_state(CheckoutStates.product)
            assert await ctx.get_state() == "CheckoutStates:product"
            await ctx.update_data(item="Pro", qty=2)
            data = await ctx.get_data()
            assert data == {"item": "Pro", "qty": 2}
            await ctx.clear()
            assert await ctx.get_state() is None
            assert await ctx.get_data() == {}
            await st.close()


async def _test_router_ask_and_testing_kit():
    bot = BotClient(token="dummy_token_for_offline_test", persist_offset=False)
    parent = Router("parent")
    child = Router("child")
    captured_errors = []

    @child.on_error()
    async def err_handler(client, upd, exc):
        captured_errors.append(str(exc))

    @child.on_update()
    async def boom_handler(client, upd):
        raise RuntimeError("boom_test")

    parent.include_router(child)
    bot.include_router(parent)
    assert len(bot.error_handlers) == 1

    # Test fake bot + make_message
    fake = FakeBot()
    upd = make_message("/start", chat_id="c99", sender_id="u42", bot=fake)
    assert upd.chat_id == "c99"
    assert upd.new_message.text == "/start"

    # Test ask() waiter resolution
    async def feed_reply():
        await asyncio.sleep(0.02)
        await bot._dispatch_update(make_message("Ali", chat_id="c_ask", message_id="m_ask"))

    feeder = asyncio.create_task(feed_reply())
    reply = await bot.ask("c_ask", text=None, timeout=2.0)
    await feeder
    assert reply.new_message.text == "Ali"

    # Test error handler routing
    await bot._dispatch_update(make_message("trigger", chat_id="c_err", message_id="m_err"))
    await asyncio.sleep(0.05)
    assert captured_errors == ["boom_test"]

    # Test metrics & health
    m = MetricsRegistry()
    m.record_request("sendMessage", 12.5, ok=True)
    snap = health_snapshot(bot, extra={"version": rubixo.__version__})
    assert snap["status"] == "ok"
    assert snap["version"] == "1.3.0"

    # Test webhook secret verification
    bot.set_webhook_secret("top-secret-key")
    class _Req:
        headers = {"X-Rubika-Secret": "top-secret-key"}
        query = {}
    class _BadReq:
        headers = {"X-Rubika-Secret": "wrong"}
        query = {}
    assert bot.verify_webhook_secret(_Req()) is True
    assert bot.verify_webhook_secret(_BadReq()) is False

    # Test Scheduler & filters.state
    from rubixo.bot import filters as bot_filters
    st = MemoryStorage()
    ctx = FSMContext(st, "c_st", "u_st")
    await ctx.set_state(CheckoutStates.product)
    sf = bot_filters.state(st, CheckoutStates.product)
    assert await sf.check(make_message("hi", chat_id="c_st", sender_id="u_st")) is True
    assert await sf.check(make_message("hi", chat_id="c_st", sender_id="other")) is False

    sched = Scheduler()
    ticks = []
    @sched.once(delay_seconds=0.01)
    async def _tick():
        ticks.append(1)
    await sched.start()
    await asyncio.sleep(0.04)
    await sched.stop()
    assert ticks == [1]


def test_demobots_compile():
    demo_dir = Path("demobot")
    scripts = sorted(demo_dir.glob("*.py"))
    assert len(scripts) == 10, f"Expected 10 demo bots, got {len(scripts)}"
    for script in scripts:
        py_compile.compile(str(script), doraise=True)


if __name__ == "__main__":
    test_exports_cli_and_links()
    test_builders_and_payment_validation()
    asyncio.run(_test_fsm_storages())
    asyncio.run(_test_router_ask_and_testing_kit())
    test_demobots_compile()
    print("ALL_RUBIXO_V8_TESTS_PASSED")
