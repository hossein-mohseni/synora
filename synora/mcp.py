from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any

from synora.constants import MANAGED_END, MANAGED_START
from synora.utils import augmented_path, home, which

# Core MCP servers Synora registers for every agent host.
MCP_SERVER_NAMES = ("codebase-memory", "semble", "graphify", "headroom")


def _abs_cmd(name: str) -> str | None:
    path = which(name)
    return str(Path(path).resolve()) if path else None


def _pick_graph_json(project_root: Path) -> Path | None:
    preferred = [
        project_root / "graphify-out" / "root" / "graph.json",
        project_root / "graphify-out" / "graph.json",
    ]
    for p in preferred:
        if p.is_file():
            return p.resolve()
    out = project_root / "graphify-out"
    if out.is_dir():
        found = sorted(out.rglob("graph.json"))
        if found:
            return found[0].resolve()
    return None


def build_mcp_servers(project_root: Path, *, use_servers_schema: bool = False) -> dict[str, dict[str, Any]]:
    """Build MCP server configs with absolute commands when possible (IDE-safe PATH)."""
    root = project_root.resolve()
    stdio = {"type": "stdio"} if use_servers_schema else {}
    servers: dict[str, dict[str, Any]] = {}

    # codebase-memory — uvx preferred; if broken uv tool env, fall back to native exe
    if which("uvx"):
        servers["codebase-memory"] = {
            **stdio,
            "command": _abs_cmd("uvx") or "uvx",
            "args": ["codebase-memory-mcp", "serve"],
        }
    cbm = _abs_cmd("codebase-memory-mcp")
    if cbm and "codebase-memory" not in servers:
        servers["codebase-memory"] = {**stdio, "command": cbm, "args": ["serve"]}

    # semble — uvx --from semble[mcp] semble  (no trailing "mcp" arg)
    if which("uvx"):
        servers["semble"] = {
            **stdio,
            "command": _abs_cmd("uvx") or "uvx",
            "args": ["--from", "semble[mcp]", "semble"],
        }
    elif which("semble"):
        servers["semble"] = {**stdio, "command": _abs_cmd("semble") or "semble", "args": []}

    # graphify — only when a graph.json exists (avoids hanging `graphify --mcp` without a graph)
    graph = _pick_graph_json(root)
    gmcp = _abs_cmd("graphify-mcp")
    if graph and gmcp:
        servers["graphify"] = {**stdio, "command": gmcp, "args": [str(graph)]}
    elif graph and which("graphify"):
        # Official: graphify <dir> --mcp serves an existing graph tree
        servers["graphify"] = {
            **stdio,
            "command": _abs_cmd("graphify") or "graphify",
            "args": [str(graph.parent if graph.name == "graph.json" else root), "--mcp"],
        }
    elif graph and which("npx"):
        servers["graphify"] = {
            **stdio,
            "command": _abs_cmd("npx") or "npx",
            "args": ["-y", "graphify-mcp-tools", "mcp", "--graph", str(root / "graphify-out")],
        }

    # headroom — headroom mcp serve (no proxy required for compress/retrieve/stats)
    headroom = _abs_cmd("headroom")
    if headroom:
        servers["headroom"] = {**stdio, "command": headroom, "args": ["mcp", "serve"]}
    elif which("uvx"):
        servers["headroom"] = {
            **stdio,
            "command": _abs_cmd("uvx") or "uvx",
            "args": ["--from", "headroom-ai[mcp]", "headroom", "mcp", "serve"],
        }

    return servers


def merge_mcp_json(path: Path, project_root: Path, key: str = "mcpServers") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    use_servers = key == "servers"
    servers = build_mcp_servers(project_root, use_servers_schema=use_servers)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        data = {}
    bucket = data.setdefault(key, {})
    for name, cfg in servers.items():
        bucket[name] = cfg
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def merge_codex_toml(path: Path, project_root: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    servers = build_mcp_servers(project_root)
    lines = [MANAGED_START]
    for name, cfg in servers.items():
        cmd = cfg["command"].replace("\\", "/")
        args = cfg.get("args") or []
        lines.append(f"[mcp_servers.{name}]")
        lines.append(f'command = "{cmd}"')
        if args:
            args_toml = ", ".join(f'"{a}"' for a in args)
            lines.append(f"args = [{args_toml}]")
        lines.append("")
    lines.append(MANAGED_END)
    block = "\n".join(lines).strip()
    try:
        content = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        content = ""
    if MANAGED_START in content:
        pattern = re.escape(MANAGED_START) + r"[\s\S]*?" + re.escape(MANAGED_END)
        content = re.sub(pattern, block, content)
    else:
        content = (content.rstrip() + "\n\n" if content.strip() else "") + block + "\n"
    path.write_text(content, encoding="utf-8")


def register_all_mcp(project_root: Path, *, dry_run: bool = False) -> list[str]:
    root = project_root.resolve()
    targets: list[tuple[Path, str]] = [
        (root / ".mcp.json", "mcpServers"),  # Claude Code (project)
        (root / ".cursor" / "mcp.json", "mcpServers"),  # Cursor (project — preferred)
        (home() / ".cursor" / "mcp.json", "mcpServers"),  # Cursor (global)
        (home() / ".gemini" / "settings.json", "mcpServers"),
        (root / ".vscode" / "mcp.json", "servers"),
        (root / ".ai-stack" / "mcp.antigravity.json", "mcpServers"),
    ]
    written: list[str] = []
    for path, key in targets:
        if dry_run:
            written.append(str(path))
            continue
        merge_mcp_json(path, root, key)
        written.append(str(path))
    codex = home() / ".codex" / "config.toml"
    if not dry_run:
        merge_codex_toml(codex, root)
    written.append(str(codex))
    return written


def mcp_has_servers(path: Path) -> bool:
    """Config presence check — keys for core Synora MCP servers."""
    if not path.exists():
        return False
    required = {"codebase-memory", "semble"}  # hard cores; graphify/headroom soft
    if path.suffix == ".toml":
        text = path.read_text(encoding="utf-8")
        return all(name in text for name in required)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return False
    for key in ("mcpServers", "servers"):
        bucket = data.get(key) or {}
        if all(name in bucket for name in required):
            return True
    return False


def mcp_server_names_in(path: Path) -> list[str]:
    if not path.exists():
        return []
    if path.suffix == ".toml":
        text = path.read_text(encoding="utf-8")
        return [n for n in MCP_SERVER_NAMES if n in text]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []
    for key in ("mcpServers", "servers"):
        bucket = data.get(key) or {}
        if isinstance(bucket, dict):
            return [n for n in MCP_SERVER_NAMES if n in bucket]
    return []


def _mcp_frame(msg: dict) -> bytes:
    body = json.dumps(msg, separators=(",", ":")).encode("utf-8")
    return f"Content-Length: {len(body)}\r\n\r\n".encode("ascii") + body


def smoke_one_mcp(
    name: str,
    command: str,
    args: list[str],
    *,
    cwd: Path | None = None,
    timeout: float = 15.0,
) -> tuple[bool, str]:
    """Spawn a stdio MCP server and require a successful initialize response."""
    env = {**os.environ, "PATH": augmented_path()}
    cmd = [command, *args]
    creationflags = 0
    if os.name == "nt":
        creationflags = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0) | getattr(
            subprocess, "CREATE_NO_WINDOW", 0
        )
    init_msg = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "synora-bootstrap", "version": "4.1"},
        },
    }
    # NDJSON initialize (many Python MCP servers); Content-Length as secondary
    payload = (json.dumps(init_msg) + "\n").encode("utf-8") + _mcp_frame(init_msg)

    try:
        proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=cwd,
            env=env,
            creationflags=creationflags,
        )
    except FileNotFoundError:
        return False, f"{name}: command not found: {command}"
    except Exception as exc:
        return False, f"{name}: spawn failed: {exc}"

    try:
        out, err = proc.communicate(input=payload, timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            proc.kill()
        except Exception:
            pass
        try:
            out, err = proc.communicate(timeout=3)
        except Exception:
            out, err = b"", b""
        return False, f"{name}: unhealthy — initialize timed out after {int(timeout)}s"
    except Exception as exc:
        try:
            proc.kill()
        except Exception:
            pass
        return False, f"{name}: unhealthy — {exc}"

    text = (out or b"").decode("utf-8", errors="replace")
    err_text = (err or b"").decode("utf-8", errors="replace").strip()[:300]
    msg = None
    if "Content-Length:" in text:
        try:
            m = re.search(r"Content-Length:\s*(\d+)\r?\n\r?\n", text, re.I)
            if m:
                start = m.end()
                length = int(m.group(1))
                msg = json.loads(text[start : start + length])
        except Exception:
            msg = None
    if msg is None:
        for line in text.splitlines():
            line = line.strip()
            if line.startswith("{") and ("result" in line or "error" in line):
                try:
                    msg = json.loads(line)
                    break
                except json.JSONDecodeError:
                    continue
    if msg and "result" in msg:
        info = (msg.get("result") or {}).get("serverInfo") or {}
        label = info.get("name") or name
        ver = info.get("version") or ""
        return True, f"{name}: initialize OK ({label} {ver})".strip()
    if msg and "error" in msg:
        return False, f"{name}: MCP error {msg['error']}"
    hint = err_text or f"no response (exit={proc.returncode})"
    return False, f"{name}: unhealthy — {hint}"


def smoke_mcp_servers(
    project_root: Path,
    *,
    timeout: float = 20.0,
) -> list[tuple[str, bool, str]]:
    """Health-check every Synora MCP server config for this project."""
    root = project_root.resolve()
    servers = build_mcp_servers(root)
    results: list[tuple[str, bool, str]] = []
    for name in MCP_SERVER_NAMES:
        cfg = servers.get(name)
        if not cfg:
            hint = {
                "graphify": "not registered (need graphify-out/**/graph.json — run Phase 4)",
                "headroom": "not registered (install headroom-ai[mcp])",
                "codebase-memory": "not registered (install codebase-memory-mcp)",
                "semble": "not registered (need uvx + semble[mcp])",
            }.get(name, "not registered (install/build first)")
            results.append((name, False, f"{name}: {hint}"))
            continue
        ok, detail = smoke_one_mcp(
            name,
            cfg["command"],
            list(cfg.get("args") or []),
            cwd=root,
            timeout=timeout,
        )
        # codebase-memory: if uvx tool env is broken, retry native binary
        if not ok and name == "codebase-memory":
            cbm = _abs_cmd("codebase-memory-mcp")
            if cbm and cbm != cfg["command"]:
                ok2, detail2 = smoke_one_mcp(name, cbm, ["serve"], cwd=root, timeout=timeout)
                if ok2:
                    ok, detail = ok2, detail2 + " [native binary]"
        results.append((name, ok, detail))
    return results
