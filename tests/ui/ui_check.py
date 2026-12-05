"""UI check driven ONLY by Vercel agent-browser (https://github.com/vercel-labs/agent-browser).

Reference implementation of the `ui` quality gate and a template for real UI suites:
open -> snapshot -i -> act on @eN refs -> assert -> console/errors -> responsive -> screenshot -> close.
Exit 0 = every assertion held; non-zero = failure. Run directly (gate) or via test_ui.py (unittest).

    python tests/ui/ui_check.py [screenshot_path]
"""
from __future__ import annotations

import functools
import http.server
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

FIXTURE = Path(__file__).parent / "fixture"
DEFAULT_SHOT = Path(__file__).resolve().parents[2] / "screenshots" / "ui-check.png"


class UIFailure(AssertionError):
    pass


def _run(exe: str, args: tuple[str, ...], timeout: int) -> tuple[int, str, str]:
    # Temp files, not pipes: the CLI auto-starts a daemon that inherits stdout/stderr, so a pipe
    # never reaches EOF and communicate() hangs forever.
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        r = subprocess.run([exe, *args], stdin=subprocess.DEVNULL, stdout=out, stderr=err, timeout=timeout)
        out.seek(0)
        err.seek(0)
        return r.returncode, out.read().decode("utf-8", "replace").strip(), err.read().decode("utf-8", "replace").strip()


def ab(*args: str) -> str:
    exe = shutil.which("agent-browser")
    if not exe:
        raise UIFailure("agent-browser not installed (npm i -g agent-browser && agent-browser install)")
    code, out, err = _run(exe, args, 60)
    if code != 0:
        raise UIFailure(f"agent-browser {' '.join(args)} -> exit {code}: {(err or out)[:300]}")
    return out


def ref(snapshot: str, role: str, name: str) -> str:
    """Return the @eN ref for `- <role> "<name>" [... ref=eN]`; refs are only valid for that snapshot."""
    m = re.search(rf'- {role} "{re.escape(name)}"[^\n]*?ref=(e\d+)', snapshot)
    if not m:
        raise UIFailure(f"no {role} '{name}' in snapshot:\n{snapshot}")
    return f"@{m.group(1)}"


def expect(cond: bool, msg: str) -> None:
    if not cond:
        raise UIFailure(msg)


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):  # keep gate output small
        pass


def serve() -> tuple[http.server.ThreadingHTTPServer, str]:
    handler = functools.partial(_Quiet, directory=str(FIXTURE))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def run(shot: Path = DEFAULT_SHOT) -> None:
    shot.parent.mkdir(parents=True, exist_ok=True)
    shot.unlink(missing_ok=True)
    srv, base = serve()
    try:
        ab("open", f"{base}/index.html")

        # form submission
        snap = ab("snapshot", "-i")
        ab("fill", ref(snap, "textbox", "Name"), "Ada")
        ab("click", ref(snap, "button", "Greet"))
        expect("Hello, Ada" in ab("get", "text", "#result"), "form submit did not render greeting")

        # interactive component (refs are stale after the DOM changed: re-snapshot)
        snap = ab("snapshot", "-i")
        ab("click", ref(snap, "button", "Show details"))
        expect(ab("is", "visible", "#details").lower().endswith("true"), "details panel not visible after toggle")

        # navigation
        snap = ab("snapshot", "-i")
        ab("click", ref(snap, "link", "About"))
        ab("wait", "--load", "networkidle")
        expect(ab("get", "title") == "About - Synora UI fixture", "navigation to About failed")
        ab("back")

        # responsive layout: no horizontal overflow on a phone viewport
        ab("set", "viewport", "375", "812")
        overflow = ab("eval", "document.documentElement.scrollWidth > window.innerWidth")
        expect(overflow.lower() == "false", f"horizontal overflow at 375px (eval={overflow})")

        # error detection
        expect(not ab("errors").strip(), "page errors present")

        ab("screenshot", str(shot))
        expect(shot.is_file() and shot.stat().st_size > 0, "screenshot not written")
    finally:
        if shutil.which("agent-browser"):
            _run(shutil.which("agent-browser"), ("close",), 30)
        srv.shutdown()
        srv.server_close()


if __name__ == "__main__":
    try:
        run(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_SHOT)
    except UIFailure as e:
        print(f"UI CHECK FAIL: {e}", file=sys.stderr)
        sys.exit(1)
    print("UI CHECK PASS (agent-browser): form, toggle, navigation, responsive, errors, screenshot")
