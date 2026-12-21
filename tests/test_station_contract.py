"""Executive station v2. All resolver processes use disposable plugin and station copies."""

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = Path("scripts/station_resolve.py")
MANIFEST = "workspace.station.json"
REPO = "agent-executive-team"
STATION_ENV = "WS_AGENT_EXECUTIVE_TEAM"
GROUPS = {
    "profile": "01_COMPANY_PROFILE",
    "strategy": "02_STRATEGY",
    "decisions": "03_DECISIONS",
    "governance": "04_GOVERNANCE",
    "partnerships": "05_PARTNERSHIPS",
    "okr": "06_OKR_KPI",
    "performance": "07_PERFORMANCE",
    "knowledge": "08_KNOWLEDGE",
    "meetings": "99_MEETING_NOTES",
}


def copy_plugin(target):
    (target / SCRIPT.parent).mkdir(parents=True)
    for name in (SCRIPT, MANIFEST):
        shutil.copyfile(ROOT / name, target / name)
    return target


@pytest.fixture
def plugin(tmp_path):
    return copy_plugin(tmp_path / "plugin copy")


def run_cli(plugin, *args, **environment):
    # Start without any inherited OPCOS_* or WS_* settings, including slot overrides.
    env = {k: os.environ[k] for k in ("SYSTEMROOT", "WINDIR") if k in os.environ}
    env.update(PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1", **environment)
    return subprocess.run(
        [sys.executable, "-B", str(plugin / SCRIPT), *args],
        cwd=plugin.parent, env=env, capture_output=True, encoding="utf-8", timeout=45,
    )


def assert_path(result, expected):
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [str(expected)]
    assert result.stderr == ""


def assert_error(result, status, code):
    assert result.returncode == status, result.stderr
    assert result.stderr.startswith(code + ":"), result.stderr
    assert result.stdout == ""


def test_resolver_matches_template_digest():
    source = (ROOT / SCRIPT).read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(source).hexdigest() == "10c4f71358dcaaba2dc142847fbcf86d085f7771c98a69d5d7689aa3ff6ff91d"


def test_executive_manifest():
    doc = json.loads((ROOT / MANIFEST).read_text(encoding="utf-8"))
    assert doc["version"] == 2
    assert doc["repo_key"] == REPO
    assert doc["station_env"] == STATION_ENV
    assert doc["area_id"] == "executive_workspace"
    assert doc["station_kind"] == "department"
    assert doc["clients"] is False
    assert "legacy_envs" not in doc
    assert doc["standalone_scaffold"] == list(GROUPS.values())
    assert doc["slots"] == {k: {"path": v} for k, v in (GROUPS | {"state": ".station"}).items()}


def test_init_preserves_frame_and_resolves_every_slot(plugin, tmp_path):
    station = tmp_path / "standalone station"
    station.mkdir()
    config = station / "station.json"
    frame = {"repo": REPO, "dept": "00", "clients": False, "map_version": 3}
    config.write_text(json.dumps(frame), encoding="utf-8")
    assert_path(run_cli(plugin, "init", "--station", station), station)
    merged = json.loads(config.read_text(encoding="utf-8"))
    assert {key: merged[key] for key in frame} == frame
    assert merged["clients"] is False
    assert merged["slots"] == json.loads((plugin / MANIFEST).read_text(encoding="utf-8"))["slots"]
    assert {p.name for p in station.iterdir() if p.is_dir()} == set(GROUPS.values())
    for key, folder in GROUPS.items():
        assert_path(run_cli(plugin, "slot", key, "--station", station), station / folder)
    assert_error(run_cli(plugin, "slot", "state", "--station", station), 3, "WS_SLOT_MISSING")
    assert not (station / ".station").exists()
    assert_path(run_cli(plugin, "slot", "state", "--station", station, "--ensure"), station / ".station")
    assert (station / ".station").is_dir()


# Stand in for the external OpcOS command. Check the forwarded arguments independently
# and return paths only, so the plugin must handle missing directories and --ensure.
FAKE_RESOLVER = """
import json
import sys
from pathlib import Path

command, repo, *args = sys.argv[1:]
assert repo == "agent-executive-team"
root = Path(__file__).resolve().parents[3]
assert args[-2:] == ["--manifest", str(root / "plugin copy" / "workspace.station.json")]
doc = json.loads(Path(args[-1]).read_text(encoding="utf-8"))
assert doc["area_id"] == "executive_workspace"
station = root / "managed" / "00_EXECUTIVE"
args = args[:-2]
if command == "station":
    assert not args
    print(station)
else:
    assert command == "slot"
    key, flag, *options = args
    assert flag == "--path-only"
    if options:
        assert options == ["--client", "demo-client"]
        assert doc["clients"] is False
        print("WS_NO_CLIENTS: synthetic station", file=sys.stderr)
        sys.exit(3)
    print(station / doc["slots"][key]["path"])
"""


@pytest.fixture(params=["standalone", "OpcOS"])
def mode(request, tmp_path):
    if request.param == "standalone":
        station = tmp_path / "standalone station"
        return station, {STATION_ENV: str(station)}
    shared = tmp_path / "system/operations/lib/ws_resolve.py"
    shared.parent.mkdir(parents=True)
    shared.write_text(FAKE_RESOLVER, encoding="utf-8")
    return tmp_path / "managed/00_EXECUTIVE", {"OPCOS_ROOT": str(tmp_path)}


def test_decisions_in_both_modes(plugin, mode):
    station, env = mode
    target = station / "03_DECISIONS"
    assert_path(run_cli(plugin, "root", **env), station)
    assert_error(run_cli(plugin, "slot", "decisions", **env), 3, "WS_SLOT_MISSING")
    assert not station.exists()
    assert_path(run_cli(plugin, "slot", "decisions", "--ensure", **env), target)
    assert target.is_dir()
    assert_path(run_cli(plugin, "slot", "decisions", **env), target)


def test_no_clients_in_both_modes(plugin, mode):
    station, env = mode
    result = run_cli(plugin, "slot", "decisions", "--client", "demo-client", "--ensure", **env)
    assert_error(result, 3, "WS_NO_CLIENTS")
    assert not station.exists()


def test_checkout_without_workspace_environment(plugin):
    (plugin / ".git").mkdir()
    assert_path(run_cli(plugin, "root"), plugin / "workspaces")
    assert not (plugin / "workspaces").exists()


@pytest.mark.parametrize("mutation", [
    "missing_slots", "absolute", "escape", "duplicate", "version", "kind",
    "escaping_scaffold", "forbidden_scaffold",
])
def test_rejects_invalid_manifest_before_writing(plugin, tmp_path, mutation):
    manifest = plugin / MANIFEST
    doc = json.loads(manifest.read_text(encoding="utf-8"))
    station = tmp_path / "station"
    error = "WS_BAD_MANIFEST"
    if mutation == "missing_slots":
        del doc["slots"]
    elif mutation in ("absolute", "escape"):
        doc["slots"]["decisions"]["path"] = tmp_path.as_posix() if mutation == "absolute" else "../outside"
    elif mutation == "version":
        doc["version"] = 99
    elif mutation == "kind":
        doc["station_kind"] = "unknown"
    elif mutation == "escaping_scaffold":
        doc["standalone_scaffold"].append("../outside")
    elif mutation == "forbidden_scaffold":
        doc["standalone_scaffold"].append("_CONFIDENTIAL")
        error = "WS_SLOT_FORBIDDEN"
    text = json.dumps(doc)
    if mutation == "duplicate":
        text = text.replace('"decisions":', '"decisions": {"path": "elsewhere"}, "decisions":', 1)
    manifest.write_text(text, encoding="utf-8")
    assert_error(run_cli(plugin, "init", "--station", station), 2, error)
    assert not station.exists()
    assert not (tmp_path / "outside").exists()


def test_local_override_stays_inside_station(plugin, tmp_path):
    station = tmp_path / "station"
    station.mkdir()
    for relative in ("drafts/memos", "../outside"):
        override = {"slots": {"decisions": {"path": relative}}}
        (station / "station.json").write_text(json.dumps(override), encoding="utf-8")
        result = run_cli(plugin, "slot", "decisions", "--station", station, "--ensure")
        if relative == "drafts/memos":
            assert_path(result, station / relative)
            assert (station / relative).is_dir()
            assert not (station / "03_DECISIONS").exists()
        else:
            assert_error(result, 2, "WS_SLOT_OUTSIDE_STATION")
            assert not (tmp_path / "outside").exists()


def test_installed_plugin_never_writes_to_cache(tmp_path):
    cache = copy_plugin(tmp_path / ".claude/plugins/cache/test" / REPO / "0.0.0")
    before = set(cache.rglob("*"))
    for args in ([], ["--station", cache / "data"]):
        result = run_cli(cache, "slot", "decisions", "--ensure", *args)
        assert_error(result, 3, "WS_STATION_UNSET")
        assert set(cache.rglob("*")) == before
