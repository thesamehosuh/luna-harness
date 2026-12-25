"""Install service definitions for this home without stopping or enabling any gateway."""

from __future__ import annotations

import hashlib
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path


def user_unit_dir() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "systemd" / "user"


def owns_gateway_unit(path: Path, home: Path) -> bool:
    """Recognize a Luna-written unit even under the old Hermes name."""
    if path.is_symlink():
        return False
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
        env = [arg for line in lines if line.startswith("Environment=")
               for arg in shlex.split(line.removeprefix("Environment="))]
        commands = [shlex.split(line.removeprefix("ExecStart="))
                    for line in lines if line.startswith("ExecStart=")]
        homes = [Path(arg.removeprefix("HERMES_HOME=")).resolve()
                 for arg in env if arg.startswith("HERMES_HOME=")]
    except (OSError, RuntimeError, ValueError):
        return False
    return (homes == [home.resolve()] and len(commands) == 1
            and commands[0][1:3] == ["-m", "luna_cli.main"]
            and any(commands[0][i:i + 2] == ["gateway", "run"] for i in range(3, len(commands[0]))))


def legacy_gateway_units(home: Path, unit_dir: Path) -> list[Path]:
    return sorted(path for path in unit_dir.glob("hermes-gateway*.service") if owns_gateway_unit(path, home))


def has_legacy_launchd_gateway(home: Path, agents: Path) -> bool:
    import plistlib
    from xml.parsers.expat import ExpatError

    for path in agents.glob("ai.hermes.gateway*.plist"):
        try:
            plist = plistlib.loads(path.read_bytes())
            pinned = Path(plist["EnvironmentVariables"]["HERMES_HOME"]).resolve()
            command = " ".join(plist["ProgramArguments"])
        except (OSError, KeyError, TypeError, ValueError, ExpatError):
            continue
        if plist.get("Label") == path.stem and pinned == home and "-m luna_cli.main " in command:
            return True
    return False


def has_legacy_windows_gateway(home: Path) -> bool:
    from hermes_cli.gateway_windows import _query_scheduled_task_xml, _startup_dir, _task_xml_leaf_values
    from hermes_constants import _get_platform_default_hermes_home

    name = "Hermes_Gateway"
    if home.parent.name == "profiles":
        name += f"_{home.name}"
    elif home != _get_platform_default_hermes_home().resolve():
        name += "_" + hashlib.sha256(str(home).encode()).hexdigest()[:8]
    extensions = (".vbs", ".cmd")
    launchers = [os.path.normcase(str(home / "gateway-service" / (name + extension))) for extension in extensions]
    task = _query_scheduled_task_xml(name)
    values = _task_xml_leaf_values(task) if task else None

    def uses_luna_launcher(value):
        return any(launcher in os.path.normcase(value) for launcher in launchers)

    if values and any(uses_luna_launcher(value) for key, value in values.items() if key.endswith("/Arguments")):
        return True
    for extension in extensions:
        startup = _startup_dir() / (name + extension)
        try:
            command = startup.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeError):
            continue
        if uses_luna_launcher(command):
            return True
    return False


def migrate_legacy_user_gateway(home: Path, target: Path) -> bool:
    """Move a stopped Luna service into Luna's namespace, without starting it."""
    candidates = legacy_gateway_units(home, target.parent)
    if not candidates:
        return False
    if len(candidates) != 1 or target.exists() or target.is_symlink():
        raise ValueError("Resolve the duplicate Luna gateway service definitions before updating")
    legacy, = candidates
    original = legacy.read_bytes()

    def run(*args):
        return subprocess.run(["systemctl", "--user", *args], check=True, capture_output=True,
                              text=True, timeout=30).stdout

    def stopped_properties():
        output = run("show", legacy.name, "-p", "FragmentPath", "-p", "ActiveState",
                     "-p", "UnitFileState", "-p", "DropInPaths", "-p", "ExecStart", "-p", "Environment")
        props = dict(line.split("=", 1) for line in output.splitlines() if "=" in line)
        loaded_env = shlex.split(props.get("Environment", ""))
        if (props.get("FragmentPath") != str(legacy) or props.get("ActiveState") not in {"inactive", "failed"}
                or "-m luna_cli.main " not in props.get("ExecStart", "")
                or f"HERMES_HOME={home}" not in loaded_env
                or props.get("DropInPaths") or not owns_gateway_unit(legacy, home) or legacy.read_bytes() != original):
            raise ValueError("Stop the legacy Luna gateway before updating its service definition")
        return props

    state = stopped_properties().get("UnitFileState")
    if state not in {"enabled", "enabled-runtime", "disabled"}:
        raise ValueError("The legacy Luna gateway has an unsupported systemd enablement state")
    enable = state != "disabled"
    runtime_flag = ("--runtime",) if state == "enabled-runtime" else ()
    with target.open("xb") as output:
        output.write(original)
    legacy_disabled = legacy_removed = False
    try:
        if enable:
            run("disable", *runtime_flag, legacy.name)
            legacy_disabled = True
        stopped_properties()
        legacy.unlink()
        legacy_removed = True
        run("daemon-reload")
        if enable:
            run("enable", *runtime_flag, target.name)
    except Exception:
        if legacy_removed:
            with legacy.open("xb") as output:
                output.write(original)
        target.unlink()
        run("daemon-reload")
        if legacy_disabled and owns_gateway_unit(legacy, home):
            run("enable", *runtime_flag, legacy.name)
        raise
    return True


def migrate_install_gateways(home: Path) -> None:
    profiles = [home, *sorted(path for path in (home / "profiles").glob("*") if path.is_dir() and not path.is_symlink())]
    if sys.platform == "darwin":
        agents = Path.home() / "Library/LaunchAgents"
        legacy = any(has_legacy_launchd_gateway(profile, agents) for profile in profiles)
    elif sys.platform == "win32":
        legacy = any(has_legacy_windows_gateway(profile) for profile in profiles)
    else:
        legacy = False
    if legacy:
        raise ValueError("An installed companion service uses Luna's old name. Remove the service in Control Center before updating.")
    if not sys.platform.startswith("linux"):
        return
    from hermes_cli.gateway import get_systemd_unit_path
    from hermes_constants import reset_hermes_home_override, set_hermes_home_override

    for profile in profiles:
        if legacy_gateway_units(profile, Path("/etc/systemd/system")):
            raise ValueError("An administrator must migrate the system-wide Luna gateway before updating")
        token = set_hermes_home_override(profile)
        try:
            migrate_legacy_user_gateway(profile, get_systemd_unit_path())
        finally:
            reset_hermes_home_override(token)


def install_units() -> list[str]:
    from hermes_cli.gateway import generate_systemd_unit, get_service_name

    home = Path(os.environ["HERMES_HOME"]).resolve()
    product = home / "luna"
    unit_dir = user_unit_dir()
    unit_dir.mkdir(parents=True, exist_ok=True)
    name = get_service_name() + ".service"
    target = unit_dir / name
    if not migrate_legacy_user_gateway(home, target):
        if (target.exists() or target.is_symlink()) and not owns_gateway_unit(target, home):
            raise ValueError(f"Luna does not own the existing gateway service at {target}")
        target.write_text(generate_systemd_unit(), encoding="utf-8")
    installed = [name]
    suffix = hashlib.sha256(str(home).encode()).hexdigest()[:8]
    for stem in ("luna-log-retention", "luna-data-retention", "luna-logger"):
        if stem == "luna-logger" and os.getenv("LUNA_LOGGER_SERVICE") != "1":
            continue
        for extension in ("service", "timer"):
            template = product / "systemd" / f"{stem}.{extension}"
            if not template.exists():
                continue
            lines = []
            for line in template.read_text(encoding="utf-8").splitlines():
                key, separator, value = line.partition("=")
                if separator and key in {"ExecStart", "Environment", "EnvironmentFile", "WorkingDirectory"}:
                    arguments = [arg.replace("@HERMES_HOME@", str(home)).replace("@REPO_ROOT@", str(home))
                                 for arg in shlex.split(value)]
                    def quote(argument: str) -> str:
                        return '"' + argument.replace("%", "%%").replace("\\", "\\\\").replace('"', '\\"') + '"'
                    line = key + "=" + " ".join(quote(arg) for arg in arguments)
                lines.append(line)
            rendered = "\n".join(lines) + "\n"
            rendered = rendered.replace(f"Unit={stem}.service", f"Unit={stem}-{suffix}.service")
            unit_name = f"{stem}-{suffix}.{extension}"
            (unit_dir / unit_name).write_text(rendered, encoding="utf-8")
            installed.append(unit_name)
    (home / ".luna-units.json").write_text(json.dumps(installed) + "\n", encoding="utf-8")
    print("==> installed service definitions (not started or enabled): " + ", ".join(installed))
    return installed


if __name__ == "__main__":
    if sys.argv[1:] == ["--migrate-only"]:
        migrate_install_gateways(Path(os.environ["HERMES_HOME"]).resolve())
    else:
        install_units()
