import argparse
from pathlib import Path
import subprocess

import pytest


def test_luna_ignores_a_shells_hermes_home(tmp_path, monkeypatch):
    from hermes_constants import _get_platform_default_hermes_home
    from luna_cli.main import luna_home

    monkeypatch.setenv("HERMES_HOME", str(tmp_path / "hermes-data"))
    assert Path(luna_home()) == _get_platform_default_hermes_home()
    monkeypatch.setenv("LUNA_HOME", str(tmp_path / "luna-data"))
    assert Path(luna_home()) == tmp_path / "luna-data"


def test_luna_rejects_hermes_data_and_aliases(tmp_path):
    from hermes_cli.product_runtime import validate_luna_home

    from_default = tmp_path / ".hermes" / "profiles" / "work"
    custom = tmp_path / "custom-hermes"
    (custom / "hermes-agent" / "hermes_cli").mkdir(parents=True)
    alias = tmp_path / "luna-alias"
    alias.symlink_to(custom, target_is_directory=True)
    for path in (from_default, custom, alias / "profiles" / "work"):
        with pytest.raises(ValueError, match="separate data directory"):
            validate_luna_home(path)
    assert validate_luna_home(tmp_path / ".luna") == tmp_path / ".luna"


def test_luna_service_and_dashboard_names_are_distinct(tmp_path, monkeypatch):
    from hermes_cli import gateway, gateway_windows
    from hermes_cli.subcommands.dashboard import _add_server_runtime_args

    home = tmp_path / ".luna"
    monkeypatch.setenv("HERMES_HOME", str(home))
    monkeypatch.setattr(gateway, "_native_service_homes", lambda: {home})
    monkeypatch.setattr(gateway_windows, "_assert_windows", lambda: None)
    assert gateway.get_service_name() == "luna-gateway"
    assert gateway.get_launchd_label() == "org.luna.companion.gateway"
    assert gateway_windows.get_task_name() == "Luna_Gateway"
    assert gateway._find_legacy_hermes_units() == []
    parser = argparse.ArgumentParser()
    _add_server_runtime_args(parser)
    assert parser.parse_args([]).port == 0
    assert parser.parse_args(["--port", "9201"]).port == 9201


def test_gateway_scan_requires_both_luna_and_its_own_home(tmp_path, monkeypatch):
    from hermes_cli import dashboard_procs, gateway

    home, foreign = tmp_path / "luna", tmp_path / "other-install"
    monkeypatch.setenv("HERMES_HOME", str(home))
    commands = {
        41111: (home, "python -m luna_cli.main gateway run"),
        41112: (home, "python -m luna_cli.main -p work gateway run"),
        41113: (foreign, "python -m luna_cli.main gateway run"),
        41114: (foreign, "python -m hermes_cli.main gateway run"),
        41115: (None, "python -m luna_cli.main gateway run"),
    }
    environments = {pid: {"HERMES_HOME": str(root)} for pid, (root, _) in commands.items() if root is not None}
    monkeypatch.setattr(dashboard_procs, "_pid_environ", environments.get)
    monkeypatch.setattr(gateway, "is_windows", lambda: False)
    monkeypatch.setattr(gateway, "_iter_proc_cmdlines", lambda _: iter((pid, cmd) for pid, (_, cmd) in commands.items()))
    monkeypatch.setattr(gateway, "_get_ancestor_pids", set)
    if not Path("/proc").is_dir():
        output = "\n".join(f"{pid} {cmd}" for pid, (_, cmd) in commands.items())
        monkeypatch.setattr(gateway.subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 0, stdout=output))
    assert gateway._scan_gateway_pids(set()) == [41111]
    assert gateway._scan_gateway_pids(set(), all_profiles=True) == [41111, 41112]


def test_luna_declines_foreign_bot_takeover(tmp_path, monkeypatch):
    from gateway import status

    monkeypatch.setenv("HERMES_HOME", str(tmp_path / ".luna"))
    monkeypatch.setattr(status, "_validated_scoped_lock_gateway_owner", lambda _: (1234, 5678, tmp_path / ".hermes"))
    monkeypatch.setattr(status, "_snapshot_gateway_children", lambda _: pytest.fail("must not touch the foreign gateway"))
    assert status.take_over_scoped_lock_holder({}) is None


def test_luna_profile_actions_leave_hermes_aliases_alone(tmp_path, monkeypatch):
    from hermes_cli import profiles

    monkeypatch.setattr(profiles, "_get_wrapper_dir", lambda: tmp_path)
    alias = tmp_path / "work"
    original = '#!/bin/sh\nexec hermes -p work "$@"\n'
    alias.write_text(original)
    assert profiles.create_wrapper_script("work") is None
    assert not profiles.remove_wrapper_script("work")
    assert profiles.build_alias_map() == {}
    assert alias.read_text() == original
