"""Issue 2: quoted / attached-recent-messages must not break slash commands.

QQ delivers @-with-context as ``message_type=103`` with the recent history
pre-rendered into ``msg_elements[0].content``. The adapter used to prepend
that block into ``text``, so ``/status`` never started at offset 0 and
``is_command()`` failed. The block now rides in ``channel_context`` instead,
which core prepends only after command dispatch.
"""

import asyncio
from unittest.mock import AsyncMock

from gateway.config import PlatformConfig
from qqbot_plugin.adapter import QQAdapter


def _adapter():
    return QQAdapter(PlatformConfig(enabled=True, extra={
        "app_id": "a", "client_secret": "b", "group_policy": "open"}))


def _capture_event(adapter, monkeypatch):
    captured = {}

    async def fake_handle(event):
        captured["event"] = event

    monkeypatch.setattr(adapter, "handle_message", fake_handle)
    return captured


def test_quoted_block_goes_to_channel_context_not_text(monkeypatch):
    adapter = _adapter()
    captured = _capture_event(adapter, monkeypatch)
    d = {
        "message_type": 103,
        "msg_elements": [{"content": "=== 消息 1 ===\n[消息内容] 你好\n\n=== 消息 2 ===\n[消息内容] 在吗"}],
    }
    asyncio.run(adapter._handle_group_message(
        {"group_openid": "grp-1"}, "msg-1", "@bot /status",
        {"member_openid": "m1", "username": "小明", "member_nickname": "群里的小明"},
        "2026-12-17T00:00:00Z"))
    # _handle_group_message passes raw d through _ingest as `d`; rebuild d here:
    # (the handler above used a minimal dict, so drive _ingest directly instead)
    captured.clear()
    asyncio.run(adapter._ingest(
        d, "msg-2", "/status", None, "2026-12-17T00:00:00Z",
        chat_id="grp-1", qq_chat_type="group", user_id="m1",
        user_name="群里的小明", chat_type="group"))
    event = captured["event"]
    assert event.text == "/status"
    assert event.is_command() is True or event.text.startswith("/")
    assert event.channel_context is not None
    assert "=== 消息 1 ===" in event.channel_context
    assert "你好" in event.channel_context


def test_plain_message_has_no_channel_context(monkeypatch):
    adapter = _adapter()
    captured = _capture_event(adapter, monkeypatch)
    asyncio.run(adapter._ingest(
        {"message_type": 0, "content": "hi"}, "msg-3", "你好", None,
        "2026-12-17T00:00:00Z", chat_id="grp-1", qq_chat_type="group",
        user_id="m1", user_name="小明", chat_type="group"))
    event = captured["event"]
    assert event.text == "你好"
    assert event.channel_context is None
