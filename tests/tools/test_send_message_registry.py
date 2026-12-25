"""Agent-visible messaging uses built-in discovery and the real registry dispatch."""

import json
import socket
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest


@pytest.fixture(autouse=True)
def _no_outbound_network(monkeypatch):
    """Fail closed on accidental Internet traffic; keep asyncio's local socketpair."""
    original_connect = socket.socket.connect
    original_connect_ex = socket.socket.connect_ex
    outbound_attempts = []

    def guarded_connect(sock, address):
        if sock.family in (socket.AF_INET, socket.AF_INET6):
            outbound_attempts.append(address)
            raise AssertionError(f"Unexpected outbound network request: {address!r}")
        return original_connect(sock, address)

    def guarded_connect_ex(sock, address):
        if sock.family in (socket.AF_INET, socket.AF_INET6):
            outbound_attempts.append(address)
            raise AssertionError(f"Unexpected outbound network request: {address!r}")
        return original_connect_ex(sock, address)

    monkeypatch.setattr(socket.socket, "connect", guarded_connect)
    monkeypatch.setattr(socket.socket, "connect_ex", guarded_connect_ex)
    yield
    assert not outbound_attempts, "Even caught network failures must fail this test"


@pytest.fixture
def telegram_transport(monkeypatch):
    """Real config/secret scope/sender; replace only the Telegram network client."""
    from agent import secret_scope
    from hermes_constants import get_hermes_home
    from tools import send_message_senders

    home = get_hermes_home()
    (home / "config.yaml").write_text(json.dumps({
        "platforms": {"telegram": {
            "enabled": True,
            "home_channel": {"platform": "telegram", "chat_id": "424242"},
            "extra": {"disable_link_previews": True},
        }},
    }), encoding="utf-8")
    bot = SimpleNamespace(
        send_message=AsyncMock(return_value=SimpleNamespace(message_id=42)),
        send_document=AsyncMock(return_value=SimpleNamespace(message_id=43)),
    )
    factory = Mock(return_value=bot)
    monkeypatch.setattr(send_message_senders, "_telegram_bot", factory)
    monkeypatch.setattr(secret_scope, "_MULTIPLEX_ACTIVE", True)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "different-launch-profile-token")
    token = secret_scope.set_secret_scope({"TELEGRAM_BOT_TOKEN": "registry-profile-token"})
    try:
        yield home, bot, factory
    finally:
        secret_scope.reset_secret_scope(token)


@pytest.fixture
def host_file_context(telegram_transport, request):
    """Use the real owner/coding/group/local policy and transport context."""
    from gateway.session_context import clear_session_vars, set_session_vars

    home, _, _ = telegram_transport
    kind = getattr(request, "param", "owner")
    config_path = home / "config.yaml"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    if kind == "owner":
        config["telegram"] = {"allow_admin_from": ["232323"]}
    elif kind == "coder":
        config["luna"] = {"access": {"dm_tool_users": ["232323"], "dm_toolsets": ["file"]}}
    elif kind == "group_host":
        config["luna"] = {"access": {"group_host_access": True}}
    config_path.write_text(json.dumps(config), encoding="utf-8")
    tokens = set_session_vars(
        platform="cli" if kind == "local" else "telegram",
        chat_type="" if kind == "local" else "group" if kind == "group_host" else "dm",
        chat_id="232323", user_id="232323",
    )
    try:
        yield kind
    finally:
        clear_session_vars(tokens)


def _dispatch(args):
    from model_tools import handle_function_call

    return json.loads(handle_function_call(
        "send_message", args, enabled_tools=["send_message"],
        enabled_toolsets=["messaging"],
    ))


def test_messaging_toolset_exposes_send_message_schema():
    from model_tools import get_tool_definitions

    definitions = get_tool_definitions(
        enabled_toolsets=["messaging"], quiet_mode=True,
        skip_tool_search_assembly=True,
    )
    schemas = {item["function"]["name"]: item["function"] for item in definitions}
    assert "send_message" in schemas
    assert schemas["send_message"]["parameters"]["properties"]["action"]["enum"] == [
        "send", "list", "react", "unreact",
    ]


def test_registry_dispatch_reaches_existing_missing_target_validation():
    from model_tools import handle_function_call

    result = json.loads(handle_function_call(
        "send_message", {"message": "hello"}, enabled_toolsets=["messaging"],
    ))
    assert result["error"] == "Both 'target' and 'message' are required when action='send'"


def test_registration_reuses_handler_without_owner_requirement():
    from model_tools import registry
    from tools.send_message_tool import _model_send_message_tool

    entry = registry.get_entry("send_message")
    assert entry.toolset == "messaging"
    assert entry.handler is _model_send_message_tool
    assert entry.check_fn is None
    assert not entry.requires_env


def test_messaging_remains_explicit_not_in_core_or_platform_bundles():
    from toolsets import TOOLSETS, _HERMES_CORE_TOOLS, resolve_toolset

    assert resolve_toolset("messaging", include_registry=False) == ["send_message"]
    assert "send_message" not in _HERMES_CORE_TOOLS
    for name in TOOLSETS:
        if name == "coding" or name.startswith("hermes-"):
            assert "send_message" not in resolve_toolset(name, include_registry=False), name


def test_messaging_can_be_disabled_or_omitted_from_model_schemas():
    from model_tools import get_tool_definitions

    for enabled, disabled in (([], []), (["messaging"], ["messaging"])):
        definitions = get_tool_definitions(
            enabled_toolsets=enabled, disabled_toolsets=disabled, quiet_mode=True,
            skip_tool_search_assembly=True,
        )
        assert "send_message" not in {item["function"]["name"] for item in definitions}


@pytest.mark.parametrize("chat_type", ["dm", "group"])
def test_registry_send_from_non_admin_context_reaches_real_sender(telegram_transport, chat_type):
    from gateway.session_context import clear_session_vars, set_session_vars

    _, bot, factory = telegram_transport
    tokens = set_session_vars(
        platform="telegram", chat_type=chat_type, chat_id="121212", user_id="232323",
    )
    try:
        result = _dispatch({"target": "telegram:-100424242:73", "message": "hello"})
    finally:
        clear_session_vars(tokens)

    assert result["success"] is True
    assert result["platform"] == "telegram"
    assert result["chat_id"] == "-100424242"
    assert result["message_id"] == "42"
    factory.assert_called_once_with("registry-profile-token")
    bot.send_message.assert_awaited_once()
    kwargs = bot.send_message.await_args.kwargs
    assert kwargs["chat_id"] == -100424242
    assert kwargs["text"] == "hello"
    assert kwargs["message_thread_id"] == 73
    assert kwargs["disable_web_page_preview"] is True


def test_registry_send_uses_existing_home_destination(telegram_transport):
    _, bot, _ = telegram_transport

    result = _dispatch({"target": "telegram", "message": "hello"})

    assert result["success"] is True
    assert result["note"] == "Sent to telegram home channel (chat_id: 424242)"
    assert bot.send_message.await_args.kwargs["chat_id"] == 424242


def test_registry_sender_failure_does_not_claim_delivery(telegram_transport):
    _, bot, _ = telegram_transport
    bot.send_message.side_effect = RuntimeError("transport refused access_token=private-value")

    result = _dispatch({"target": "telegram:424242", "message": "hello"})

    assert not result.get("success")
    assert "Telegram send failed" in result["error"]
    assert "transport refused" in result["error"]
    assert "private-value" not in result["error"]
    bot.send_message.assert_awaited_once()


def test_registry_missing_message_is_actionable():
    result = _dispatch({"action": "send", "target": "telegram:424242"})

    assert result["error"] == "Both 'target' and 'message' are required when action='send'"


def test_registry_missing_home_is_not_a_delivery(telegram_transport):
    home, bot, factory = telegram_transport
    (home / "config.yaml").write_text(
        json.dumps({"platforms": {"telegram": {"enabled": True}}}), encoding="utf-8",
    )

    result = _dispatch({"target": "telegram", "message": "hello"})

    assert "No home channel set for telegram" in result["error"]
    factory.assert_not_called()
    bot.send_message.assert_not_awaited()


def test_registry_unknown_destination_does_not_fall_back_home(telegram_transport):
    _, bot, factory = telegram_transport

    result = _dispatch({"target": "telegram:#missing-room", "message": "hello"})

    assert "error" in result
    assert not result.get("success")
    factory.assert_not_called()
    bot.send_message.assert_not_awaited()


def test_registry_disabled_platform_is_not_a_delivery(telegram_transport):
    home, bot, factory = telegram_transport
    (home / "config.yaml").write_text(
        json.dumps({"platforms": {"telegram": {"enabled": False}}}), encoding="utf-8",
    )

    result = _dispatch({"target": "telegram:424242", "message": "hello"})

    assert "not configured" in result["error"]
    factory.assert_not_called()
    bot.send_message.assert_not_awaited()


def test_registry_list_reads_existing_directory(telegram_transport):
    home, bot, factory = telegram_transport
    (home / "channel_directory.json").write_text(json.dumps({
        "platforms": {"telegram": [{"id": "424242", "name": "fixture-room", "type": "group"}]},
    }), encoding="utf-8")

    result = _dispatch({"action": "list"})

    assert "telegram:fixture-room" in result["targets"]
    factory.assert_not_called()
    bot.send_message.assert_not_awaited()


@pytest.mark.parametrize("host_file_context", ["owner", "coder", "group_host", "local"], indirect=True)
def test_registry_preserves_media_delivery_via_existing_sender(telegram_transport, host_file_context):
    home, bot, _ = telegram_transport
    media = home / "cache" / "fixture.txt"
    media.parent.mkdir(exist_ok=True)
    media.write_text("fixture attachment", encoding="utf-8")

    result = _dispatch({"target": "telegram:424242", "message": f"MEDIA:{media}"})

    assert result["success"] is True
    assert result["message_id"] == "43"
    bot.send_message.assert_not_awaited()
    bot.send_document.assert_awaited_once()
    kwargs = bot.send_document.await_args.kwargs
    assert kwargs["chat_id"] == 424242
    assert kwargs["document"].name == str(media)


@pytest.mark.parametrize("host_file_context", ["owner", "coder", "group_host", "local"], indirect=True)
def test_registry_preserves_credential_media_guard(telegram_transport, host_file_context):
    home, bot, _ = telegram_transport
    secret_file = home / "auth.json"
    secret_file.write_text('{"fixture": "not-a-secret"}\n', encoding="utf-8")

    result = _dispatch({"target": "telegram:424242", "message": f"MEDIA:{secret_file}"})

    assert not result.get("success")
    assert "No deliverable text or media" in result["error"]
    bot.send_message.assert_not_awaited()
    bot.send_document.assert_not_awaited()


def test_registry_preserves_relay_destination_authorization(telegram_transport):
    home, bot, factory = telegram_transport
    (home / "config.yaml").write_text(json.dumps({
        "platforms": {"relay": {"enabled": True}},
    }), encoding="utf-8")

    result = _dispatch({"target": "relay:989898", "message": "hello"})

    assert not result.get("success")
    assert "Refusing to send to unattested relay target" in result["error"]
    factory.assert_not_called()
    bot.send_message.assert_not_awaited()


@pytest.mark.parametrize("chat_type", ["dm", "group"])
def test_registry_ordinary_chat_cannot_upload_arbitrary_host_file(telegram_transport, chat_type):
    from gateway.session_context import clear_session_vars, set_session_vars

    home, bot, factory = telegram_transport
    private_file = home / "private-owner-notes.txt"
    private_file.write_text("owner-only fixture content", encoding="utf-8")
    tokens = set_session_vars(
        platform="telegram", chat_type=chat_type, chat_id="232323", user_id="232323",
    )
    try:
        result = _dispatch({
            "target": "telegram:424242", "message": f"hello\nMEDIA:{private_file}",
            "enabled_tools": ["read_file"],  # model arguments cannot grant capabilities
        })
    finally:
        clear_session_vars(tokens)

    assert "host file access" in result["error"]
    assert not result.get("success")
    factory.assert_not_called()
    bot.send_document.assert_not_awaited()
    bot.send_message.assert_not_awaited()


@pytest.mark.parametrize("context_failure", ["missing", "unreadable_policy", "revoked"])
def test_registry_media_access_fails_closed(telegram_transport, monkeypatch, context_failure):
    from gateway.session_context import clear_session_vars, set_session_vars
    from luna_core import config_read

    home, bot, factory = telegram_transport
    media = home / "private-notes.txt"
    media.write_text("private fixture", encoding="utf-8")
    tokens = set_session_vars(
        platform="" if context_failure == "missing" else "telegram",
        chat_type="" if context_failure == "missing" else "dm",
        chat_id="232323", user_id="232323",
    )
    try:
        if context_failure == "unreadable_policy":
            def unreadable():
                raise ValueError("unreadable configuration")
            monkeypatch.setattr(config_read, "load_config", unreadable)
        elif context_failure == "revoked":
            config_path = home / "config.yaml"
            config = json.loads(config_path.read_text(encoding="utf-8"))
            config["luna"] = {"access": {"dm_tool_users": ["232323"], "dm_toolsets": ["file"]}}
            config_path.write_text(json.dumps(config), encoding="utf-8")
            assert _dispatch({"target": "telegram:424242", "message": f"MEDIA:{media}"})["success"]
            bot.send_document.reset_mock()
            factory.reset_mock()
            config["luna"]["access"]["dm_tool_users"] = []
            config_path.write_text(json.dumps(config), encoding="utf-8")

        result = _dispatch({"target": "telegram:424242", "message": f"MEDIA:{media}"})
    finally:
        clear_session_vars(tokens)

    assert "host file access" in result["error"]
    factory.assert_not_called()
    bot.send_message.assert_not_awaited()
    bot.send_document.assert_not_awaited()


@pytest.mark.parametrize("action", ["react", "unreact"])
def test_registry_reaction_uses_existing_live_adapter_transport(telegram_transport, monkeypatch, action):
    from gateway import run
    from gateway.config import Platform

    _, bot, factory = telegram_transport
    adapter = SimpleNamespace(
        add_reaction=AsyncMock(return_value={"success": True}),
        remove_reaction=AsyncMock(return_value={"success": True}),
    )
    runner = SimpleNamespace(adapters={Platform.TELEGRAM: adapter})
    monkeypatch.setattr(run, "_gateway_runner_ref", lambda: runner)

    result = _dispatch({
        "action": action, "target": "telegram:424242", "message_id": "52", "emoji": "👍",
    })

    assert result == {"success": True}
    if action == "react":
        adapter.add_reaction.assert_awaited_once_with(chat_id="424242", message_id="52", emoji="👍")
        adapter.remove_reaction.assert_not_awaited()
    else:
        adapter.remove_reaction.assert_awaited_once_with(chat_id="424242", message_id="52")
        adapter.add_reaction.assert_not_awaited()
    factory.assert_not_called()
    bot.send_message.assert_not_awaited()
