"""synora upgrade: version compare, survey statuses, repair/upgrade routing, scoped re-sync (no network, fake HOME)."""
from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from synora import upgrade as up
from synora.manifest import read_manifest, write_manifest

BY = {t.name: t for t in up.TOOLS}


def fake_fetch(table):
    return lambda url: table.get(url)


PYPI = "https://pypi.org/pypi/{}/json"


class VersionCase(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(up.parse_version("rtk 0.42.4"), (0, 42, 4))
        self.assertEqual(up.parse_version("graphifyy v0.9.25"), (0, 9, 25))
        self.assertEqual(up.parse_version("v1.3.0"), (1, 3, 0))
        self.assertIsNone(up.parse_version("failed to locate pyvenv.cfg"))
        self.assertIsNone(up.parse_version(None))

    def test_latest_falls_through_sources(self):
        f = fake_fetch({PYPI.format("codebase-memory-mcp"): {"info": {"version": "0.12.1"}}})  # github feed fails
        self.assertEqual(up.latest_version(BY["codebase-memory-mcp"], f), "0.12.1")
        gh = fake_fetch({"https://api.github.com/repos/rtk-ai/rtk/releases/latest": {"tag_name": "v1.3.0"}})
        self.assertEqual(up.latest_version(BY["rtk"], gh), "1.3.0")
        self.assertIsNone(up.latest_version(BY["semble"], fake_fetch({})))  # offline

    def test_latest_synora(self):
        f = fake_fetch({"https://api.github.com/repos/hossein-mohseni/synora/tags": [{"name": "v4.1.3"}, {"name": "v4.10.0"}, {"name": "x"}]})
        self.assertEqual(up.latest_synora(f), "4.10.0")  # numeric, not lexical
        self.assertIsNone(up.latest_synora(fake_fetch({})))


class ProbeCase(unittest.TestCase):
    def probe(self, name, *, listed, version_rc=2, version_out=""):
        done = mock.Mock(returncode=version_rc, stdout=version_out)
        with mock.patch.object(up, "which", lambda n: "/bin/" + n), \
                mock.patch.object(up, "_uv_versions", lambda: listed), \
                mock.patch.object(up, "run", lambda *a, **k: done):
            return up.installed_version(BY[name])

    def test_uv_tool_without_version_flag_is_ok(self):  # semble has no --version
        self.assertEqual(self.probe("semble", listed={"semble": "0.5.2"}), ("ok", "0.5.2"))

    def test_dead_uv_venv_is_broken(self):  # absent from `uv tool list`, --version fails
        self.assertEqual(self.probe("codebase-memory-mcp", listed={}), ("broken", None))

    def test_plain_binary_uses_version_flag(self):
        self.assertEqual(self.probe("rtk", listed={}, version_rc=0, version_out="rtk 0.42.4"), ("ok", "0.42.4"))

    def test_missing(self):
        with mock.patch.object(up, "which", lambda n: None):
            self.assertEqual(up.installed_version(BY["rtk"]), ("missing", None))


class SurveyCase(unittest.TestCase):
    def test_statuses(self):
        probe = {"codebase-memory-mcp": ("broken", None), "graphify": ("ok", "0.9.25"), "semble": ("ok", "0.8.0"),
                 "rtk": ("missing", None), "agent-browser": ("ok", "0.45.0")}
        f = fake_fetch({
            PYPI.format("codebase-memory-mcp"): {"info": {"version": "0.12.1"}},
            PYPI.format("graphifyy"): {"info": {"version": "0.9.126"}},
            PYPI.format("semble"): {"info": {"version": "0.8.0"}},
            # rtk + agent-browser feeds unreachable
        })
        rows = {r.tool.name: r.status for r in up.survey(f, lambda t: probe[t.name])}
        self.assertEqual(rows, {"codebase-memory-mcp": "broken", "graphify": "outdated", "semble": "current",
                                "rtk": "missing", "agent-browser": "unknown"})


class StepsCase(unittest.TestCase):
    def steps(self, name, status, *, uv_owned=False, exe="/bin/x", have=lambda n: True):
        with mock.patch.object(up, "which", lambda n: exe if n == name else None):
            return up.upgrade_steps(up.Row(BY[name], status), uv_owned=uv_owned, have=have)

    def test_broken_uv_tool_is_reinstalled_not_upgraded(self):
        self.assertEqual(self.steps("codebase-memory-mcp", "broken", uv_owned=True),
                         [["uv", "tool", "install", "codebase-memory-mcp", "--reinstall"]])

    def test_healthy_uv_tool_is_upgraded(self):
        self.assertEqual(self.steps("semble", "outdated", uv_owned=True), [["uv", "tool", "upgrade", "semble"]])

    def test_native_binary_uses_its_installer(self):
        (cmd,) = self.steps("codebase-memory-mcp", "outdated", uv_owned=False)
        self.assertIn("install.sh", cmd)

    def test_agent_browser_self_upgrades_then_installs_engine(self):
        self.assertEqual(self.steps("agent-browser", "outdated", exe="/ab"), [["/ab", "upgrade"], ["/ab", "install"]])

    def test_rtk_cargo_install_detected_by_path(self):
        (cmd,) = self.steps("rtk", "outdated", exe="C:\\Users\\u\\.cargo\\bin\\rtk.exe")
        self.assertEqual(cmd[:2], ["cargo", "install"])

    def test_rtk_without_bash_falls_back_to_npm(self):
        (cmd,) = self.steps("rtk", "outdated", exe="/usr/bin/rtk", have=lambda n: n != "bash")
        self.assertEqual(cmd[:3], ["npm", "install", "-g"])

    def test_healthy_non_uv_python_tool_is_not_shadowed(self):
        self.assertEqual(self.steps("semble", "outdated", uv_owned=False), [])

    def test_no_route_returns_empty(self):
        self.assertEqual(self.steps("semble", "outdated", uv_owned=True, have=lambda n: False), [])


class RunCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.root, self.home = base / "proj", base / "home"
        self.root.mkdir()
        self.home.mkdir()
        env = mock.patch.dict(os.environ, {"HOME": str(self.home), "USERPROFILE": str(self.home)})
        env.start()
        self.addCleanup(env.stop)
        self.versions = {t.name: ("ok", "1.0.0") for t in up.TOOLS}
        self.versions["rtk"] = ("missing", None)
        self.versions["semble"] = ("ok", "0.5.0")
        self.fetch = fake_fetch({
            PYPI.format("codebase-memory-mcp"): {"info": {"version": "1.0.0"}},
            PYPI.format("graphifyy"): {"info": {"version": "1.0.0"}},
            PYPI.format("semble"): {"info": {"version": "0.8.0"}},
            "https://registry.npmjs.org/agent-browser/latest": {"version": "1.0.0"},
            "https://api.github.com/repos/rtk-ai/rtk/releases/latest": {"tag_name": "v1.0.0"},
            "https://api.github.com/repos/hossein-mohseni/synora/tags": [],
        })
        for target, new in (("installed_version", lambda t: self.versions[t.name]), ("uv_managed", lambda p: True),
                            ("which", lambda n: "/bin/" + n)):
            p = mock.patch.object(up, target, new)
            p.start()
            self.addCleanup(p.stop)
        h = mock.patch("synora.bootstrap._report_mcp_health")  # would spawn real MCP servers
        h.start()
        self.addCleanup(h.stop)
        self.ran: list = []

    def runner(self, cmd):
        self.ran.append(cmd)
        if cmd[:3] == ["uv", "tool", "upgrade"]:
            self.versions["semble"] = ("ok", "0.8.0")
        return True

    def test_check_reports_without_changing_anything(self):
        code = up.run_upgrade(self.root, check=True, runner=self.runner, fetch=self.fetch)
        self.assertEqual((code, self.ran), (1, []))  # semble outdated -> 1

    def test_upgrades_only_what_exists(self):
        code = up.run_upgrade(self.root, runner=self.runner, skip_configs=True, fetch=self.fetch)
        self.assertEqual(code, 0)
        self.assertEqual(self.ran, [["uv", "tool", "upgrade", "semble"]])  # rtk missing -> untouched

    def test_install_missing_opt_in(self):
        self.versions["rtk"] = ("missing", None)
        up.run_upgrade(self.root, runner=self.runner, install_missing=True, skip_configs=True, fetch=self.fetch)
        self.assertTrue(any("rtk" in str(c) for c in self.ran))

    def test_failed_upgrade_exits_nonzero(self):
        self.assertEqual(up.run_upgrade(self.root, runner=lambda c: False, skip_configs=True, fetch=self.fetch), 1)

    def test_resync_touches_selected_agents_only_and_records_versions(self):
        write_manifest(self.root, host="cursor", tools={}, src_roots=["."], selected_agents=["cursor"])
        up.run_upgrade(self.root, runner=self.runner, fetch=self.fetch)
        files = {p.relative_to(self.root).as_posix() for p in self.root.rglob("*") if p.is_file()}
        self.assertTrue(any(f.startswith(".cursor/rules/") for f in files))
        self.assertFalse([f for f in files if f in ("AGENTS.md", "CLAUDE.md", "GEMINI.md") or f.startswith(".claude/")])
        self.assertFalse(list(self.home.rglob("*.toml")))  # no codex config
        m = read_manifest(self.root)
        self.assertEqual(m["tools"]["semble"], "0.8.0")
        self.assertEqual(m["selectedAgents"], ["cursor"])


if __name__ == "__main__":
    unittest.main()
