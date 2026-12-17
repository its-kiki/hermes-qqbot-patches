"""Inbound sender names: QQ group/C2C/DM handlers forward ``user_name`` to ``_ingest``.

Without it, ``label_shared_sender`` in core never attributes a shared-session
message — the agent cannot tell who in the group spoke. The guild handler
already forwarded a name; group/C2C/DM did not.

These tests use ``asyncio.run`` wrappers so they also pass under a bare
pytest without pytest-asyncio installed.
"""

import asyncio
from unittest.mock import AsyncMock

from gateway.config import PlatformConfig
from qqbot_plugin.adapter import QQAdapter


def _adapter(extra):
    return QQAdapter(PlatformConfig(enabled=True, extra=extra))


def test_group_message_forwards_member_nickname(monkeypatch):
    adapter = _adapter({"app_id": "a", "client_secret": "b", "group_policy": "open"})
    ingest = AsyncMock()
    monkeypatch.setattr(adapter, "_ingest", ingest)
    author = {"member_openid": "member-1", "username": "小明", "member_nickname": "群里的小明"}
    asyncio.run(adapter._handle_group_message(
        {"group_openid": "grp-1"}, "msg-1", "@bot hi", author, "2026-12-17T00:00:00Z"))
    ingest.assert_awaited_once()
    kwargs = ingest.await_args.kwargs
    assert kwargs["user_name"] == "群里的小明"
    assert kwargs["user_id"] == "member-1"


def test_group_message_falls_back_to_username(monkeypatch):
    adapter = _adapter({"app_id": "a", "client_secret": "b", "group_policy": "open"})
    ingest = AsyncMock()
    monkeypatch.setattr(adapter, "_ingest", ingest)
    author = {"member_openid": "member-1", "username": "小明", "member_nickname": ""}
    asyncio.run(adapter._handle_group_message(
        {"group_openid": "grp-1"}, "msg-1", "@bot hi", author, "2026-12-17T00:00:00Z"))
    assert ingest.await_args.kwargs["user_name"] == "小明"


def test_group_message_without_name_forwards_none(monkeypatch):
    adapter = _adapter({"app_id": "a", "client_secret": "b", "group_policy": "open"})
    ingest = AsyncMock()
    monkeypatch.setattr(adapter, "_ingest", ingest)
    author = {"member_openid": "member-1"}
    asyncio.run(adapter._handle_group_message(
        {"group_openid": "grp-1"}, "msg-1", "@bot hi", author, "2026-12-17T00:00:00Z"))
    assert ingest.await_args.kwargs["user_name"] is None


def test_c2c_message_forwards_username(monkeypatch):
    adapter = _adapter({"app_id": "a", "client_secret": "b", "dm_policy": "open"})
    ingest = AsyncMock()
    monkeypatch.setattr(adapter, "_ingest", ingest)
    monkeypatch.setenv("GATEWAY_ALLOW_ALL_USERS", "true")
    author = {"user_openid": "user-1", "username": "Alice"}
    asyncio.run(adapter._handle_c2c_message(
        {}, "msg-1", "hello", author, "2026-12-17T00:00:00Z"))
    ingest.assert_awaited_once()
    assert ingest.await_args.kwargs["user_name"] == "Alice"


def test_guild_dm_forwards_username(monkeypatch):
    adapter = _adapter({"app_id": "a", "client_secret": "b", "dm_policy": "open"})
    ingest = AsyncMock()
    monkeypatch.setattr(adapter, "_ingest", ingest)
    monkeypatch.setenv("GATEWAY_ALLOW_ALL_USERS", "true")
    author = {"id": "user-9", "username": "Bob"}
    asyncio.run(adapter._handle_dm_message(
        {"guild_id": "guild-1"}, "msg-1", "hello", author, "2026-12-17T00:00:00Z"))
    ingest.assert_awaited_once()
    assert ingest.await_args.kwargs["user_name"] == "Bob"
