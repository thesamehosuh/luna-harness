"""Explicit coding grants for trusted Telegram DMs, without owner status."""
from types import SimpleNamespace

import pytest

from luna_core.surface_policy import toolsets


def dm(user_id="84", **changes):
    fields = {"platform": "telegram", "chat_type": "dm", "user_id": user_id, "chat_id": user_id}
    return SimpleNamespace(**(fields | changes))


def config(**access):
    return {"luna": {"access": access}, "telegram": {"allow_admin_from": ["42"]}}


@pytest.mark.parametrize("chat_type", ["dm", "group", "supergroup", "channel", "forum"])
@pytest.mark.parametrize("access", [{}, {"dm_tool_users": [], "dm_toolsets": [], "group_toolsets": ["web", "people", "memory"]}])
def test_messaging_is_baseline_for_every_admitted_chat(chat_type, access):
    source = dm(chat_type=chat_type, chat_id="84" if chat_type == "dm" else "-900")
    requested = ["messaging", "file", "terminal", "memory", "session_search", "luna_settings"]
    enabled = toolsets(config(**access), source, requested)
    assert "messaging" in enabled
    assert not {"file", "terminal", "session_search", "luna_settings"} & set(enabled)
    if chat_type == "dm":
        assert "memory" not in enabled


@pytest.mark.parametrize("chat_type", ["dm", "group"])
def test_messaging_still_respects_platform_tool_selection(chat_type):
    source = dm(chat_type=chat_type, chat_id="84" if chat_type == "dm" else "-900")
    assert toolsets(config(), source, ["web", "file"]) == ["web"]
    assert toolsets(config(), source, []) == []


def test_revoking_coding_access_does_not_revoke_ordinary_messaging():
    cfg = config(dm_tool_users=["84"], dm_toolsets=["file"])
    requested = ["messaging", "file", "luna_settings", "memory"]
    assert toolsets(cfg, dm(), requested) == ["file", "messaging"]
    cfg["luna"]["access"]["dm_tool_users"] = []
    assert toolsets(cfg, dm(), requested) == ["messaging"]


def test_trusted_dm_receives_requested_coding_tools():
    requested = ["web", "file", "terminal", "skills", "delegation", "code_execution", "todo"]
    granted = toolsets(config(dm_tool_users=["84"]), dm(), requested)
    assert granted == sorted(requested)


def test_grant_is_an_intersection_with_configured_surface_tools():
    cfg = config(dm_tool_users=["84"], dm_toolsets=["file", "skills"])
    assert toolsets(cfg, dm(), ["web", "file", "terminal"]) == ["file", "web"]


@pytest.mark.parametrize("access", [{}, {"dm_tool_users": []}, {"dm_tool_users": ["85"]}])
def test_unlisted_dm_keeps_safe_defaults(access):
    assert toolsets(config(**access), dm(), ["web", "people", "file"]) == ["people", "web"]


@pytest.mark.parametrize("changes", [
    {"platform": "discord"}, {"platform": None}, {"platform": ""},
    {"chat_id": "85"}, {"chat_id": "-84"}, {"chat_id": None},
    {"chat_type": "group"}, {"chat_type": "supergroup"}, {"chat_type": "channel"},
    {"chat_type": "forum"}, {"chat_type": ""}, {"chat_type": None},
])
def test_grant_requires_verified_telegram_private_chat(changes):
    assert toolsets(config(dm_tool_users=["84"]), dm(**changes), ["web", "file"]) == ["web"]


@pytest.mark.parametrize("user_id", ["", "0", "084", "-84", "84 ", "*", "٨٤", "display-name"])
def test_malformed_transport_ids_never_match_grants(user_id):
    assert toolsets(config(dm_tool_users=[user_id]), dm(user_id), ["web", "file"]) == ["web"]


@pytest.mark.parametrize("users", [None, "84", 84, True, {"84": True}, [True], [{}], [["84"]]])
def test_malformed_user_list_fails_closed(users):
    assert toolsets(config(dm_tool_users=users), dm(), ["web", "file"]) == ["web"]


@pytest.mark.parametrize("grants", [None, "terminal", 1, True, {"terminal": True}, [{}], [None]])
def test_malformed_tool_list_fails_closed(grants):
    cfg = config(dm_tool_users=["84"], dm_toolsets=grants)
    assert toolsets(cfg, dm(), ["web", "terminal"]) == ["web"]


@pytest.mark.parametrize("user_id", [84, "84"])
def test_numeric_and_string_configuration_ids_work(user_id):
    assert toolsets(config(dm_tool_users=[user_id]), dm(), ["file"]) == ["file"]


def test_platform_enum_from_real_gateway_is_supported():
    from gateway.config import Platform
    assert toolsets(config(dm_tool_users=["84"]), dm(platform=Platform.TELEGRAM), ["file"]) == ["file"]


@pytest.mark.parametrize("extra", [{}, {"dm_toolsets": [
    "memory", "session_search", "luna_settings", "messaging", "cronjob", "*", "unknown_toolset", "file",
]}])
def test_grants_never_enable_owner_or_unrecognized_toolsets(extra):
    requested = ["web", "file", "memory", "session_search", "luna_settings", "messaging", "cronjob", "unknown_toolset"]
    assert toolsets(config(dm_tool_users=["84"], **extra), dm(), requested) == ["file", "messaging", "web"]


def test_trusted_dm_does_not_become_an_owner_memory_context():
    from luna_core.surface_policy import private_memory_allowed, agent_scope_kwargs
    cfg = config(dm_tool_users=["84"])
    assert not private_memory_allowed(cfg, "dm", "84", platform="telegram", chat_id="84")
    assert agent_scope_kwargs(cfg, dm())["skip_context_files"] is True


def test_owner_keeps_existing_capabilities():
    cfg = config(dm_tool_users=["84"], dm_toolsets=[])
    requested = ["web", "memory", "file", "session_search", "cronjob"]
    assert toolsets(cfg, dm("42"), requested) == sorted([*requested, "luna_settings"])


def test_removing_user_or_tool_takes_effect_on_next_resolution():
    cfg = config(dm_tool_users=["84"], dm_toolsets=["file"])
    requested = ["web", "file"]
    assert toolsets(cfg, dm(), requested) == ["file", "web"]
    cfg["luna"]["access"]["dm_toolsets"] = []
    assert toolsets(cfg, dm(), requested) == ["web"]
    cfg["luna"]["access"]["dm_toolsets"] = ["file"]
    cfg["luna"]["access"]["dm_tool_users"] = []
    assert toolsets(cfg, dm(), requested) == ["web"]
