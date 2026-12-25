"""Dashboard persistence and gateway resolution for trusted DM coding tools."""
import copy

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from gateway.config import Platform
from gateway.session import SessionSource


def source(user_id="84", **changes):
    return SessionSource(**({"platform": Platform.TELEGRAM, "chat_type": "dm",
                            "user_id": user_id, "chat_id": user_id} | changes))


@pytest.fixture
def dashboard(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    monkeypatch.setenv("LUNA_HOME", str(tmp_path))
    (tmp_path / "config.yaml").write_text("telegram:\n  allow_admin_from: ['42']\nluna: {}\n")
    from hermes_cli.web_routers.config_env import config_router, router
    from hermes_cli.web_server import _active_session_token, _require_token
    app = FastAPI()
    app.include_router(config_router, dependencies=[Depends(_require_token)])
    app.include_router(router, dependencies=[Depends(_require_token)])
    with TestClient(app, headers={"X-Hermes-Session-Token": _active_session_token()}) as client:
        yield client


def runner(monkeypatch):
    from gateway.run import GatewayRunner
    instance = GatewayRunner.__new__(GatewayRunner)
    instance.adapters = {}
    monkeypatch.setattr(instance, "_delivery_adapter_for", lambda source: None)
    return instance


def test_dashboard_saves_and_revokes_grant_through_real_gateway_resolver(dashboard, monkeypatch):
    from hermes_cli.config import read_raw_config
    instance = runner(monkeypatch)
    payload = {"platform_toolsets": {"telegram": ["web", "people", "file", "terminal", "skills", "session_search", "memory"]},
               "luna": {"access": {"dm_tool_users": ["84"], "dm_toolsets": ["file", "skills"]}}}
    response = dashboard.put("/api/config", json={"config": payload})
    assert response.status_code == 200, response.text
    saved = dashboard.get("/api/config?include_defaults=false").json()
    assert saved["luna"]["access"] == payload["luna"]["access"]
    assert read_raw_config()["luna"]["access"] == payload["luna"]["access"]
    assert saved["telegram"]["allow_admin_from"] == ["42"]
    allowed, _ = instance._resolve_turn_toolsets(saved, source(), "telegram")
    assert allowed == ["file", "people", "skills", "web"]
    assert instance._resolve_turn_toolsets(saved, source("85"), "telegram")[0] == ["people", "web"]
    assert instance._resolve_turn_toolsets(saved, source(chat_type="group", chat_id="-900"), "telegram")[0] == ["memory", "people", "web"]

    signature = instance._agent_config_signature("test-model", {}, allowed, "")
    response = dashboard.put("/api/config", json={"config": {"luna": {"access": {"dm_tool_users": []}}}})
    assert response.status_code == 200, response.text
    revoked = dashboard.get("/api/config?include_defaults=false").json()
    restricted, _ = instance._resolve_turn_toolsets(revoked, source(), "telegram")
    assert restricted == ["people", "web"]
    assert signature != instance._agent_config_signature("test-model", {}, restricted, "")


@pytest.mark.parametrize("user_id,changes", [
    ("84", {}),  # trusted coder
    ("85", {}),  # ordinary admitted DM, no coding grant
    ("85", {"chat_type": "group", "chat_id": "-900"}),
    ("85", {"chat_type": "supergroup", "chat_id": "-900"}),
    ("85", {"chat_type": "forum", "chat_id": "-900", "thread_id": "7"}),
])
def test_real_gateway_exposes_send_message_to_all_admitted_users(monkeypatch, user_id, changes):
    from model_tools import get_tool_definitions

    cfg = {
        "telegram": {"allow_admin_from": ["42"]},
        "platform_toolsets": {"telegram": [
            "web", "people", "messaging", "file", "terminal", "skills", "memory",
            "session_search", "luna_settings", "cronjob",
        ]},
        "luna": {"access": {
            "dm_tool_users": ["84"], "dm_toolsets": ["file", "skills"],
            # Existing saved groups must not require a separate messaging grant.
            "group_toolsets": ["web", "people", "memory"],
        }},
    }
    instance = runner(monkeypatch)
    enabled, disabled = instance._resolve_turn_toolsets(cfg, source(user_id, **changes), "telegram")
    assert "messaging" in enabled
    names = {item["function"]["name"] for item in get_tool_definitions(
        enabled, disabled, quiet_mode=True, skip_tool_search_assembly=True,
    )}
    assert "send_message" in names
    assert not {"luna_settings", "session_search", "cronjob_manage"} & names
    if user_id != "84":
        assert not {"read_file", "write_file", "terminal", "execute_code"} & names
    if not changes:
        assert "private_memory" not in names

    # The global/platform off switch remains authoritative, including for admitted users.
    cfg["agent"] = {"disabled_toolsets": ["messaging"]}
    enabled, disabled = instance._resolve_turn_toolsets(cfg, source(user_id, **changes), "telegram")
    assert "messaging" not in enabled
    names = {item["function"]["name"] for item in get_tool_definitions(
        enabled, disabled, quiet_mode=True, skip_tool_search_assembly=True,
    )}
    assert "send_message" not in names
    cfg["platform_toolsets"]["telegram"] = []
    assert instance._resolve_turn_toolsets(cfg, source(user_id, **changes), "telegram")[0] == []


def test_trusted_dm_still_cannot_call_owner_settings(monkeypatch):
    import json
    from gateway import session_context
    from luna_core import assistant_settings
    monkeypatch.setattr(assistant_settings, "_owners", lambda: {"42"})
    session_context.set_session_vars(platform="telegram", chat_type="dm", user_id="84",
                                     chat_id="84", message_id="8", cron_session="")
    try:
        result = json.loads(assistant_settings.tool_handler({"action": "inspect"}))
        assert result["ok"] is False
    finally:
        session_context.reset_session_vars()


def test_portable_profile_does_not_export_or_import_transport_grants():
    from luna_cli.profile_transfer import portable_config
    local = {"luna": {"access": {"dm_tool_users": ["84"], "dm_toolsets": ["file"]}}}
    cleaned, omitted = portable_config(copy.deepcopy(local))
    assert "access" not in cleaned.get("luna", {})
    assert "luna.access" in omitted
