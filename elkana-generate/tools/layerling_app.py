"""Open Layerling in its own app window (never a browser tab) and get an editor for the AI.

    python layerling_app.py new     # a fresh design in the app window; prints its editorNumber (JSON)
    python layerling_app.py show    # start the app / bring its window to the front; lists the editors

One window, one editor, however many designs: `new` reuses the app's window, so save the current design
(layerling_save_project) before starting the next one. Never call layerling_open_editor: it opens a
browser tab.

macOS: the Layerling app answers layerling-app://new (installed by `/elkana-generate install`).
Windows: the app is a Chrome/Edge app window; `new` starts it when it isn't open, otherwise it asks the
user to click "Create new 3D design" in that window (exit code 2).
"""
import json
import pathlib
import subprocess
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from elkana_config import HOME, MAC, WINDOWS  # noqa: E402
from lyl import call  # noqa: E402


def editors():
    r = call("list_editors")
    return (r if isinstance(r, dict) else {}).get("editors", [])


def app_supports_new():
    for app in (pathlib.Path.home() / "Applications/Layerling.app", pathlib.Path("/Applications/Layerling.app")):
        plist = app / "Contents/Info.plist"
        if plist.exists() and "layerling-app" in plist.read_text(errors="ignore"):
            return True
    return False


def start_app():
    if MAC:
        subprocess.run(["open", "-a", "Layerling"], check=False)
    elif WINDOWS:
        subprocess.run(["wscript", str(HOME / "bin" / "layerling-app.vbs")], check=False)
    else:  # Linux: the launcher made by install-linux.sh
        subprocess.Popen(["sh", str(HOME / "bin" / "layerling-app")], start_new_session=True)


def wait_for(pred, timeout=60):
    end = time.time() + timeout
    while time.time() < end:
        eds = editors()
        hit = pred(eds)
        if hit:
            return hit
        time.sleep(1)
    return None


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "show"
    before = {(e["editorNumber"], e.get("projectId")) for e in editors()}
    if cmd == "show":
        if MAC and app_supports_new():
            subprocess.run(["open", "layerling-app://show"], check=False)
        else:
            start_app()
        print(json.dumps({"editors": editors()}, indent=1))
        return
    if cmd != "new":
        raise SystemExit(__doc__)
    if MAC and app_supports_new():
        subprocess.run(["open", "layerling-app://new"], check=False)
    elif not before:
        start_app()
        print("The Layerling app is opening: click 'Create new 3D design' in it.", file=sys.stderr)
    else:
        print("Click 'Create new 3D design' (or Home, then it) in the Layerling window.", file=sys.stderr)
        sys.exit(2)
    # the app window keeps its editorNumber when it loads a new design: look for a new (editor, design) pair
    fresh = wait_for(lambda eds: next((e for e in eds if (e["editorNumber"], e.get("projectId")) not in before), None))
    if not fresh:
        raise SystemExit("No new Layerling editor connected within 60 s: open the Layerling app and click "
                         "'Create new 3D design'.")
    print(json.dumps({"editor": fresh, "editorNumber": fresh["editorNumber"]}, indent=1))


if __name__ == "__main__":
    main()
