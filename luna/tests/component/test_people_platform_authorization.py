"""Platform-scoped evidence is required for group people writes."""
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

from luna_core import db, people
from luna_core.identity import IdentityRegistry
from luna_core.room import record_inbound


def test_ambiguous_message_cannot_authorize_cross_platform_write(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    monkeypatch.setenv("LUNA_HOME", str(tmp_path))
    (tmp_path / "config.yaml").write_text("memory: {user_profile_enabled: true}\n")
    conn = db.connect(tmp_path / "luna-state.db")
    db.init_db(conn)
    registry = IdentityRegistry(conn)
    registry.upsert_auto("telegram", "victim")
    registry.upsert_auto("discord", "victim")
    people.observe_member(registry, "discord", "same-room", "victim", thread_id="topic")
    record_inbound(conn, message_id="discord-message", chat_id="same-room", thread_id="topic", user_id="victim", content="hello")
    from gateway import session_context
    values = {"HERMES_SESSION_PLATFORM": "telegram", "HERMES_SESSION_CHAT_TYPE": "group", "HERMES_SESSION_CHAT_ID": "same-room", "HERMES_SESSION_THREAD_ID": "topic", "HERMES_SESSION_USER_ID": "sender"}
    monkeypatch.setattr(session_context, "get_session_env", lambda key, default=None: values.get(key, default))
    result = json.loads(people.tool_handler({"action": "upsert", "user_id": "victim", "role": "forged"}))
    assert result["ok"] is False
    assert not people.read().get(("telegram", "victim", "group", "same-room:topic:topic"))
    # A real observation on Telegram makes this same write permissible.
    people.observe_member(registry, "telegram", "same-room", "victim", thread_id="topic")
    result = json.loads(people.tool_handler({"action": "upsert", "user_id": "victim", "role": "observed"}))
    assert result["ok"] is True
    conn.close()


def test_legacy_platform_keyed_membership_migrates_without_guessing_topics(tmp_path):
    conn = db.connect(tmp_path / "legacy.db")
    conn.execute("CREATE TABLE people_membership (platform TEXT NOT NULL, chat_id TEXT NOT NULL, user_id TEXT NOT NULL, PRIMARY KEY(platform,chat_id,user_id))")
    conn.execute("INSERT INTO people_membership VALUES ('telegram', 'room', 'member')")
    conn.commit()
    db.init_db(conn)
    registry = IdentityRegistry(conn)
    assert people.allowed_ids(registry, platform="telegram", chat_type="group", chat_id="room", user_id=None, config={}) == ["member"]
    assert people.allowed_ids(registry, platform="telegram", chat_type="group", chat_id="room", thread_id="topic", user_id=None, config={}) == []
    assert people.allowed_ids(registry, platform="discord", chat_type="group", chat_id="room", user_id=None, config={}) == []
    conn.close()


def test_real_group_ingress_records_platform_and_topic_for_writes(tmp_path, monkeypatch):
    conn = db.connect(tmp_path / "luna-state.db")
    db.init_db(conn)
    registry = IdentityRegistry(conn)
    plugin_path = Path(__file__).resolve().parents[2] / "plugins/luna-room/__init__.py"
    spec = importlib.util.spec_from_file_location("people_authorization_room", plugin_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "_index_conn", lambda: conn)
    source = SimpleNamespace(platform="telegram", chat_type="group", chat_id="room", user_id="member", user_name="Member", thread_id="topic")
    event = SimpleNamespace(source=source, text="/help", message_id="1", raw_message=None)
    module._inject(event, SimpleNamespace(), None)
    assert people.allowed_ids(registry, platform="telegram", chat_type="group", chat_id="room", thread_id="topic", user_id=None, config={}) == ["member"]
    assert people.allowed_ids(registry, platform="telegram", chat_type="group", chat_id="room", thread_id="other", user_id=None, config={}) == []
    assert people.allowed_ids(registry, platform="discord", chat_type="group", chat_id="room", thread_id="topic", user_id=None, config={}) == []
    conn.close()
