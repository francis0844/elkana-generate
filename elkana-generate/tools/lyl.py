"""Drive Layerling through its MCP server from a script, when the AI client hasn't loaded the
layerling MCP tools yet (e.g. right after install, before a restart). Same tools, same arguments.

CLI:     python lyl.py list_editors
         python lyl.py create_shape '{"kind": "box", "width": 20, "depth": 20, "height": 10}' --editor 12345
         python lyl.py capture_image '{"face": "front-right-top"}' --image shot.png
Python:  from lyl import call, use_editor;  use_editor("My design");  call("list_objects")

Tool names are given without the "layerling_" prefix. The server is started through the
wrapper the installer wrote (~/.elkana/bin/layerling-mcp), which supplies the URL and token.
"""
import atexit
import base64
import json
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from elkana_config import CFG, HOME, WINDOWS  # noqa: E402


def _wrapper():
    p = CFG["paths"].get("layerling_mcp")
    if p and pathlib.Path(p).exists():
        return p
    p = HOME / "bin" / ("layerling-mcp.cmd" if WINDOWS else "layerling-mcp")
    if p.exists():
        return str(p)
    raise SystemExit("Layerling MCP wrapper not found. Run `/elkana-generate install` first.")


_p = None
_i = [0]
ED = {}


def _start():
    global _p
    if _p is None:
        _p = subprocess.Popen([_wrapper()], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, text=True, encoding="utf-8", shell=WINDOWS)
        atexit.register(_p.terminate)
        rpc("initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                           "clientInfo": {"name": "elkana-generate", "version": "1"}})
        _p.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n")
        _p.stdin.flush()


def rpc(method, params):
    _i[0] += 1
    _p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": _i[0], "method": method, "params": params}) + "\n")
    _p.stdin.flush()
    while True:
        line = _p.stdout.readline()
        if not line:
            raise RuntimeError("Layerling MCP server stopped")
        msg = json.loads(line)
        if msg.get("id") == _i[0]:
            return msg


def tools():
    _start()
    return rpc("tools/list", {})["result"]["tools"]


def call(tool, img=None, **args):
    """Call layerling_<tool>. img: save a returned image (capture_image) to this path."""
    _start()
    if ED and tool != "list_editors" and "editorNumber" not in args:
        args["editorNumber"] = ED["n"]
    r = rpc("tools/call", {"name": "layerling_" + tool, "arguments": args})
    if "error" in r:
        raise RuntimeError(r["error"])
    res, out = r["result"], []
    for c in res.get("content", []):
        if c["type"] == "image" and img:
            pathlib.Path(img).write_bytes(base64.b64decode(c["data"]))
        elif c["type"] == "text":
            try:
                out.append(json.loads(c["text"]))
            except Exception:
                out.append(c["text"])
    if res.get("isError"):
        raise RuntimeError(out)
    return out[0] if len(out) == 1 else out


def _pick(eds, project_id, project_name, number):
    """Resolve one matching editor. Never fall back to a different project when the ID is known."""
    matches = eds
    for key, value in (("projectId", project_id), ("editorNumber", number)):
        if value is not None:
            matches = [e for e in matches if e.get(key) == value]
    if project_name and not project_id:
        matches = [e for e in matches if e.get("projectName") == project_name]
    return matches[0] if len(matches) == 1 else None



def _bridge_report():
    """What the local Layerling server itself reports, for a useful error message."""
    import os
    import urllib.request
    paths = CFG["paths"]
    base = os.environ.get("LAYERLING_URL") or paths.get("layerling_url") or "http://127.0.0.1:3000"
    req = urllib.request.Request(base.rstrip("/") + "/api/layerling-mcp")
    token = os.environ.get("LAYERLING_MCP_TOKEN", "").strip()
    tok = pathlib.Path(paths.get("layerling_token_file") or HOME / "layerling-token")
    if not token and tok.is_file():
        token = tok.read_text(encoding="utf-8").strip()
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            n = len(json.loads(r.read().decode("utf-8")).get("editors", []))
        return f"the Layerling server at {base} is running but reports {n} connected editor(s)"
    except Exception as exc:  # server down, wrong port or token
        return f"the Layerling server at {base} did not answer ({exc})"


def use_editor(project_name=None, number=None, project_id=None, wait=60):
    """Send every later call to one editor tab, chosen by project ID, project name or editorNumber.

    An editor that is open but asleep (window minimized, behind the lock screen or throttled by
    the browser) stops sending heartbeats and drops out of list_editors. Before giving up this
    brings the Layerling app forward once and keeps looking for `wait` seconds."""
    import time
    deadline, woke = time.time() + wait, False
    while True:
        eds = call("list_editors")["editors"]
        e = _pick(eds, project_id, project_name, number)
        if e:
            ED["n"] = e["editorNumber"]
            return e
        if time.time() >= deadline:
            break
        if not woke:
            woke = True
            app = pathlib.Path(__file__).resolve().parent / "layerling_app.py"
            subprocess.run([sys.executable, str(app), "show"], stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, timeout=90)
        time.sleep(3)
    want = project_id or project_name or number or "any design"
    seen = ", ".join(f"{x.get('projectName')} (#{x['editorNumber']})" for x in eds) or "none"
    raise SystemExit(
        f"No connected Layerling editor for {want}: {_bridge_report()}; editors seen: {seen}. "
        "If the design is open, click into its window (a sleeping window stops reporting), "
        "or open the local Layerling URL in the agent's own browser to wake the bridge; "
        "see reference/layerling.md, 'Reconnecting to an open editor'.")


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("tool")
    ap.add_argument("args", nargs="?", default="{}")
    ap.add_argument("--editor", type=int)
    ap.add_argument("--image")
    a = ap.parse_args()
    kw = json.loads(a.args)
    if a.editor:
        kw["editorNumber"] = a.editor
    print(json.dumps(call(a.tool, img=a.image, **kw), indent=1)[:20000])
