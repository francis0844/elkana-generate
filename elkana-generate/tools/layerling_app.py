"""Open Layerling and identify the editor without clicking through the interface."""
import json
import os
import pathlib
import plistlib
import subprocess
import sys
import time
import uuid
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import Request, urlopen

from elkana_config import CFG, HOME, MAC, WINDOWS
from lyl import call


def native_app():
    for app in (pathlib.Path.home() / "Applications/Layerling.app", pathlib.Path("/Applications/Layerling.app")):
        plist = app / "Contents/Info.plist"
        if plist.exists() and "layerling-app" in plist.read_text(errors="ignore"):
            return app
    return None


def start_app(query=""):
    if MAC:
        if app := native_app():
            subprocess.run(
                ["open", "-a", str(app), "layerling-app://" + ("new" + query if query else "show")],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
            )
        elif query:
            raise RuntimeError("Install Elkana's native Layerling launcher to create a project on macOS.")
        else:
            subprocess.run(["open", "-a", "Layerling"], check=True)
    elif WINDOWS:
        subprocess.Popen(
            ["cscript.exe", "//B", "//Nologo", str(HOME / "bin" / "layerling-app.vbs"), query],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
    else:
        subprocess.Popen(
            ["sh", str(HOME / "bin" / "layerling-app"), query], start_new_session=True,
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )


def new_project(timeout=50):
    if not WINDOWS:
        return _new_project(timeout)
    import msvcrt

    # A CLI call and an MCP call can run in different processes.
    lock_path = HOME / "layerling-project-launch.lock"
    with lock_path.open("a+b") as launch_lock:
        launch_lock.seek(0)
        try:
            msvcrt.locking(launch_lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as error:
            raise RuntimeError("Layerling is already creating a project. Wait for the current launch.") from error
        try:
            return _new_project(timeout)
        finally:
            launch_lock.seek(0)
            msvcrt.locking(launch_lock.fileno(), msvcrt.LK_UNLCK, 1)


def _new_project(timeout):
    paths = CFG["paths"]
    url = os.environ.get("LAYERLING_URL") or paths.get("layerling_url") or "http://127.0.0.1:3000"
    endpoint = urlsplit(url)
    if endpoint.scheme not in ("http", "https") or endpoint.hostname not in ("localhost", "127.0.0.1", "::1"):
        raise ValueError("A new project can only be launched in the local Layerling app.")
    token = os.environ.get("LAYERLING_MCP_TOKEN", "").strip()
    token_path = pathlib.Path(paths.get("layerling_token_file") or HOME / "layerling-token")
    if not token and token_path.is_file():
        token = token_path.read_text().strip()
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    request = Request(f"{url.rstrip('/')}/api/layerling-mcp", headers=headers)

    def editors():
        try:
            with urlopen(request, timeout=2) as response:
                return json.load(response)["editors"]
        except HTTPError as error:
            raise RuntimeError(f"Layerling's MCP bridge returned HTTP {error.code}. Check the installer and connector settings.") from error
        except (URLError, TimeoutError):
            return []

    app = native_app() if MAC else None
    supports_marker = not MAC or bool(
        app and plistlib.loads((app / "Contents/Info.plist").read_bytes()).get("ElkanaLaunchMarker")
    )
    before = {editor["projectId"] for editor in editors() if editor.get("projectId")}
    marker = uuid.uuid4().hex
    start_app("?" + urlencode({"editor": "1", "elkanaLaunch": marker}))
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        fresh = [
            editor for editor in editors()
            if editor.get("projectId") and editor["projectId"] not in before
            and (not supports_marker or parse_qs(urlsplit(editor.get("url") or "").query).get("elkanaLaunch") == [marker])
        ]
        if len(fresh) == 1:
            return fresh[0]
        if len(fresh) > 1:
            raise RuntimeError("Several editors opened. Check Layerling's Designs list before trying again.")
        time.sleep(0.5)
    raise RuntimeError(
        "Layerling did not report a new project. Check the app and its Designs list before retrying."
    )


def main():
    command = sys.argv[1] if len(sys.argv) > 1 else "show"
    if command == "show":
        start_app()
        result = call("list_editors")
    elif command == "new":
        editor = new_project()
        result = {"editor": editor, "editorNumber": editor["editorNumber"], "projectId": editor["projectId"]}
    else:
        raise SystemExit("Usage: layerling_app.py [show|new]")
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error)) from error
