"""Comprehensive offline unittest suite for Rubixo v1.3.0 upgrades and all 7 Demo Bots."""
import asyncio
import importlib.util
import sys
import tempfile
import types
import unittest
from pathlib import Path


def _stub_missing(name: str, attrs=None) -> None:
    try:
        if importlib.util.find_spec(name) is not None:
            return
    except (ModuleNotFoundError, ValueError):
        pass
    parts = name.split(".")
    for i in range(1, len(parts) + 1):
        mod_name = ".".join(parts[:i])
        if mod_name not in sys.modules:
            m = types.ModuleType(mod_name)
            m.__path__ = []
            sys.modules[mod_name] = m
            if i > 1:
                setattr(sys.modules[".".join(parts[:i - 1])], parts[i - 1], m)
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
    ("aiohttp", {"ClientSession": object, "TCPConnector": object, "ClientTimeout": lambda **k: k, "FormData": object, "ClientError": Exception}),
    ("aiohttp.client_exceptions", {"ClientError": Exception, "ClientConnectorError": Exception, "ClientResponseError": Exception, "ContentTypeError": Exception, "ServerDisconnectedError": Exception, "ServerTimeoutError": Exception}),
    ("aiohttp.web", {"Request": object, "Response": lambda **k: k, "Application": object, "json_response": lambda x: x, "run_app": lambda *a, **k: None}),
    ("aiofiles", {"open": open}),
    ("markdownify", {"markdownify": lambda x, **k: x}),
    ("mutagen", {"File": lambda *a, **k: None}),
]:
    _stub_missing(_m, _a)

import rubixo
from rubixo import BotClient, MetricsRegistry, Router, health_snapshot
from rubixo.testing import FakeBot, make_message


class RubixoV130Test(unittest.TestCase):
    def test_version_and_py_typed(self):
        self.assertEqual(rubixo.__version__, "1.3.0")
        self.assertTrue((Path(rubixo.__file__).parent / "py.typed").exists())

    def test_health_snapshot_reads_real_bot_attributes(self):
        bot = BotClient(token="test-token-123", persist_offset=False)
        bot.running = True
        bot.set_webhook_secret("top-secret-key")

        @bot.on_update()
        async def _h(c, u):
            pass

        snap = bot.health({"env": "test"})
        self.assertTrue(snap["running"])
        self.assertGreaterEqual(snap["handlers"], 1)
        self.assertTrue(snap["webhook_secret_configured"])
        self.assertEqual(snap["env"], "test")

    def test_metrics_prometheus_and_reset(self):
        m = MetricsRegistry()
        m.record_request("sendMessage", 42.5, ok=True)
        m.record_update(handled=True)
        prom = m.to_prometheus()
        self.assertIn("rubixo_api_requests_total 1", prom)
        self.assertIn('rubixo_api_method_requests_total{method="sendMessage"} 1', prom)
        m.reset()
        self.assertEqual(m.api_requests, 0)
        self.assertEqual(m.updates_received, 0)

    def test_router_command_shorthand_and_cycle_guard(self):
        r1 = Router("r1")
        r2 = Router("r2")

        @r1.command("ping", "p")
        async def _ping(c, u):
            pass

        self.assertEqual(len(r1.iter_routes()), 1)
        r1.include_router(r2)
        with self.assertRaises(ValueError):
            r2.include_router(r1)

    def test_fakebot_supports_moderation_ask_and_download(self):
        async def _run():
            fb = FakeBot()
            fb.register_fake_file("f_123", b"hello-rubixo")
            fb.queue_reply(make_message("Alice", client=fb))
            reply = await fb.ask("c1", "Name?")
            self.assertEqual(reply.new_message.text, "Alice")
            await fb.pin_chat_message("c1", "m1")
            await fb.ban_chat_member("c1", "u9")
            with tempfile.TemporaryDirectory() as td:
                saved = await fb.download_file("f_123", Path(td) / "out.bin", resume=True)
                self.assertEqual(saved.read_bytes(), b"hello-rubixo")
            self.assertEqual(fb.last_call.method, "download_file")

        asyncio.run(_run())

    def test_all_demobots_import_and_sanitize_cleanly(self):
        demobot_dir = Path(__file__).resolve().parent.parent / "demobot"
        py_files = sorted(demobot_dir.glob("*.py"))
        self.assertEqual(len(py_files), 10)
        for f in py_files:
            spec = importlib.util.spec_from_file_location(f.stem, f)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            if f.name == "04_media_downloader_bot.py":
                self.assertEqual(mod.sanitize_filename("../../etc/passwd", "id1"), "passwd")
            if f.name == "10_offline_testing_demo.py":
                asyncio.run(mod.run_demo())


if __name__ == "__main__":
    unittest.main()
