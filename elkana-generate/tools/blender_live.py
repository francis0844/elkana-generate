"""Run a clicker sculpt script in the user's open Blender, so they watch it being made.

    <python> <tools>/blender_live.py <layerling_dir>/source/blender/<slug>_sculpt.py
    <python> <tools>/blender_live.py --check          # is the live Blender reachable? (starts it if not)
    <python> <tools>/blender_live.py --code "<python>" # run a snippet (quick tweaks, a viewport look)

This talks straight to the Blender MCP add-on (127.0.0.1:9876), so it works in every AI app whether or
not the app has loaded the Blender connector's tools. If Blender isn't open it starts Blender (the add-on
starts its server with Blender) and waits for it. The script runs with __name__ == '__main__' and
__file__ set, its printed output comes back here, and the exit code is 1 when it raises.

Only when Blender can't be started or reached does this exit with code 3: then run the same script
headless (`<blender> -b --factory-startup --python <script>`) and tell the user there is no live view.
"""
import json
import socket
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
HOST, PORT = '127.0.0.1', 9876


def reachable():
    try:
        socket.create_connection((HOST, PORT), timeout=2).close()
        return True
    except OSError:
        return False


def start_blender(wait=120):
    if reachable():
        return True
    try:
        import elkana_config as c
        exe = (c.CFG.get('paths') or {}).get('blender')
    except Exception:
        exe = None
    if not exe or not Path(exe).exists():
        print('Blender is not set up (paths.blender): run the install step for Blender.')
        return False
    app = next((p for p in Path(exe).parents if p.suffix == '.app'), None)
    print('Opening Blender so you can watch the sculpt ...', flush=True)
    if sys.platform == 'darwin' and app:
        subprocess.Popen(['open', '-a', str(app)])
    else:
        subprocess.Popen([exe], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True,
                         creationflags=getattr(subprocess, 'DETACHED_PROCESS', 0) if sys.platform == 'win32' else 0)
    t = time.time()
    while time.time() - t < wait:
        if reachable():
            time.sleep(2)                        # let the add-on finish starting
            return True
        time.sleep(1.5)
    print('Blender opened but its MCP add-on did not answer on port 9876: is the add-on enabled?')
    return False


def run(code, timeout=1800):
    s = socket.create_connection((HOST, PORT), timeout=timeout)
    s.sendall(json.dumps({'type': 'execute_code', 'params': {'code': code}}).encode())
    buf = b''
    while True:
        chunk = s.recv(1 << 16)
        if not chunk:
            break
        buf += chunk
        try:
            return json.loads(buf)
        except ValueError:
            continue
    return json.loads(buf or b'{}')


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 2
    if not start_blender():
        return 3
    if args[0] == '--check':
        r = run('import bpy\nprint("Blender", bpy.app.version_string, "live")')
        print(json.dumps(r.get('result', r))[:400])
        return 0 if r.get('status') == 'success' else 1
    if args[0] == '--code':
        code = args[1]
    else:
        path = Path(args[0]).resolve()
        code = (f"__f = {str(path)!r}\n"
                "exec(compile(open(__f).read(), __f, 'exec'), {'__name__': '__main__', '__file__': __f})\n")
    t = time.time()
    r = run(code)
    res = r.get('result', {})
    out = res.get('result') if isinstance(res, dict) else res
    if out:
        print(out)
    err = r.get('status') != 'success' or (isinstance(res, dict) and res.get('error'))
    print(f"{'FAILED' if err else 'done'} in Blender ({time.time() - t:.0f} s)")
    if err:
        print(json.dumps(r)[:4000])
    return 1 if err else 0


if __name__ == '__main__':
    sys.exit(main())
