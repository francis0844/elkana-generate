#!/usr/bin/env python3
"""Register the elkana-generate skill and the MCP connectors (Layerling, Blender) in every AI app on this computer.

Works on macOS, Windows and Linux with only the Python standard library. The installers call it at
the end; you can also run it on its own:

    python register_clients.py                 register in every AI app found
    python register_clients.py --check         only report, change nothing
    python register_clients.py --list          show the apps it knows and whether they were found
    python register_clients.py --only cursor,gemini
    python register_clients.py --all           also apps that were not found (creates their config)
    python register_clients.py --remove        take the skill and the connectors out again
    python register_clients.py --no-blender    leave the Blender connector out

Apps (an app is used when its folder or command exists):
    claude-code     Claude Code CLI, and the Code tab of the Claude desktop app   ~/.claude/skills, `claude mcp add`
    claude-desktop  Claude desktop app, chat (connector only; the skill as a zip to upload)
    codex           OpenAI Codex CLI / app / IDE extension                        ~/.codex/skills, ~/.codex/config.toml
    cursor          Cursor                                                       ~/.cursor/skills, ~/.cursor/mcp.json
    gemini          Gemini CLI                                                   ~/.gemini/skills, ~/.gemini/settings.json
    windsurf        Windsurf                                                     ~/.codeium/windsurf/skills, mcp_config.json
    vscode          VS Code with GitHub Copilot (agent mode)                     ~/.copilot/skills, <VS Code user>/mcp.json
    opencode        OpenCode                                                     reads ~/.claude/skills, opencode.json
    agents          shared Agent Skills folder used by other apps                ~/.agents/skills

Every change to an existing config file keeps a one-time copy next to it (<file>.elkana-backup).
Status lines: OK | DONE | SKIP | WARN | MISSING. Exit code 0 = fine, 2 = something left to do.
"""
import argparse
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import zipfile

WINDOWS = sys.platform.startswith("win")
MAC = sys.platform == "darwin"
SKILL_NAME = "elkana-generate"
LAYERLING_SKILL = "layerling-mcp-skill"
# The Blender connector (community "MCP for Blender"), pinned so the server matches the add-on that
# scripts/setup_blender.py installs from the same package. Change both together.
BLENDER_MCP = "mcp-for-blender@2.6.6"
MISSING = []


def ok(m): print(f"OK      {m}")
def done(m): print(f"DONE    {m}")
def skip(m): print(f"SKIP    {m}")
def warn(m): print(f"WARN    {m}")
def miss(m): print(f"MISSING {m}"); MISSING.append(m)


def have(cmd):
    return shutil.which(cmd) is not None


def user_config_dir(home):
    """Where desktop apps keep their settings (Application Support / %APPDATA% / ~/.config)."""
    if WINDOWS:
        return pathlib.Path(os.environ.get("APPDATA", home / "AppData" / "Roaming"))
    if MAC:
        return home / "Library" / "Application Support"
    return pathlib.Path(os.environ.get("XDG_CONFIG_HOME", home / ".config"))


# ---------------------------------------------------------------- config file helpers

def backup(path):
    b = path.with_name(path.name + ".elkana-backup")
    if path.exists() and not b.exists():
        shutil.copy2(path, b)


def load_json(path):
    """Returns (data, error). Accepts // and /* */ comments and trailing commas (VS Code style)."""
    if not path.exists() or not path.read_text(encoding="utf-8").strip():
        return {}, None
    text = path.read_text(encoding="utf-8")
    try:
        return json.loads(text), None
    except json.JSONDecodeError:
        pass
    # strip comments outside strings, then trailing commas
    out, i, n, in_str = [], 0, len(text), False
    while i < n:
        c = text[i]
        if in_str:
            out.append(c)
            if c == "\\" and i + 1 < n:
                out.append(text[i + 1]); i += 1
            elif c == '"':
                in_str = False
        elif c == '"':
            in_str = True; out.append(c)
        elif text.startswith("//", i):
            while i < n and text[i] != "\n":
                i += 1
            continue
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            i = n if j < 0 else j + 2
            continue
        else:
            out.append(c)
        i += 1
    cleaned = re.sub(r",(\s*[}\]])", r"\1", "".join(out))
    try:
        return json.loads(cleaned), None
    except json.JSONDecodeError as e:
        return None, str(e)


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    backup(path)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def json_server(path, key, name, entry, args, label):
    """Put (or with --remove take out) data[key][name] = entry in a JSON config file."""
    data, err = load_json(path)
    if data is None:
        warn(f"{label}: could not read {path} ({err}). Add this by hand under \"{key}\": "
             + json.dumps({name: entry}))
        return
    servers = data.get(key) if isinstance(data.get(key), dict) else {}
    current = servers.get(name)
    if args.remove:
        if current is None:
            ok(f"{label}: no {name} connector")
        elif args.check:
            warn(f"{label}: {name} connector would be removed from {path}")
        else:
            servers.pop(name); data[key] = servers; write_json(path, data)
            done(f"{label}: {name} connector removed from {path}")
        return
    if current == entry:
        ok(f"{label}: {name} connector in {path}")
    elif args.check:
        miss(f"{label}: {name} connector in {path}")
    else:
        servers[name] = entry; data[key] = servers; write_json(path, data)
        done(f"{label}: {name} connector {'updated' if current else 'added'} in {path}")


# ---------------------------------------------------------------- skills

def same_dir(a, b):
    try:
        return a.exists() and b.exists() and a.resolve() == b.resolve()
    except OSError:
        return False


def copy_skill(src, skills_dir, name, args, label):
    dest = skills_dir / name
    if args.remove:
        if not dest.exists():
            ok(f"{label}: no skill {name}")
        elif args.check:
            warn(f"{label}: skill {name} would be removed from {skills_dir}")
        elif same_dir(src, dest):
            warn(f"{label}: not removing {dest}, it is the folder the installer runs from")
        else:
            shutil.rmtree(dest); done(f"{label}: skill {name} removed from {skills_dir}")
        return
    if src is None or not (src / "SKILL.md").exists():
        return
    if same_dir(src, dest):
        ok(f"{label}: skill {name} in {skills_dir} (running from there)"); return
    if args.check:
        (ok if (dest / "SKILL.md").exists() else miss)(f"{label}: skill {name} in {skills_dir}"); return
    skills_dir.mkdir(parents=True, exist_ok=True)
    if dest.is_symlink() or dest.is_file():
        dest.unlink()
    elif dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(src, dest, ignore=shutil.ignore_patterns("__pycache__", ".DS_Store", "*.pyc"))
    done(f"{label}: skill {name} -> {dest}")


def skill_zip(src, out, args, label):
    """A zip for apps where skills are uploaded (Claude desktop / claude.ai: Settings > Capabilities)."""
    if args.remove:
        if out.exists() and not args.check:
            out.unlink(); done(f"{label}: removed {out}")
        return
    if args.check:
        (ok if out.exists() else skip)(f"{label}: skill zip {out}"); return
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(src.rglob("*")):
            if f.is_file() and "__pycache__" not in f.parts and f.name != ".DS_Store":
                z.write(f, pathlib.Path(src.name) / f.relative_to(src))
    done(f"{label}: skill zip for upload -> {out}")


# ---------------------------------------------------------------- the apps

def clients(home):
    ucfg = user_config_dir(home)
    xdg = pathlib.Path(os.environ.get("XDG_CONFIG_HOME", home / ".config"))
    vscode_dirs = [ucfg / v / "User" for v in ("Code", "Code - Insiders", "VSCodium")]
    return {
        "claude-code": dict(label="Claude Code", found=have("claude") or (home / ".claude").exists(),
                            skills=home / ".claude" / "skills"),
        "claude-desktop": dict(label="Claude desktop (chat)", found=(ucfg / "Claude").exists(),
                               json=ucfg / "Claude" / "claude_desktop_config.json", key="mcpServers", style="std"),
        "codex": dict(label="Codex", found=have("codex") or (home / ".codex").exists(),
                      skills=home / ".codex" / "skills"),
        "cursor": dict(label="Cursor", found=have("cursor") or (home / ".cursor").exists(),
                       skills=home / ".cursor" / "skills", json=home / ".cursor" / "mcp.json",
                       key="mcpServers", style="std"),
        "gemini": dict(label="Gemini CLI", found=have("gemini") or (home / ".gemini").exists(),
                       skills=home / ".gemini" / "skills", json=home / ".gemini" / "settings.json",
                       key="mcpServers", style="gemini"),
        "windsurf": dict(label="Windsurf", found=have("windsurf") or (home / ".codeium" / "windsurf").exists(),
                         skills=home / ".codeium" / "windsurf" / "skills",
                         json=home / ".codeium" / "windsurf" / "mcp_config.json", key="mcpServers", style="std"),
        "vscode": dict(label="VS Code (Copilot)", found=any(d.exists() for d in vscode_dirs) or have("code"),
                       skills=home / ".copilot" / "skills",
                       json_many=[d / "mcp.json" for d in vscode_dirs if d.exists()] or [vscode_dirs[0] / "mcp.json"],
                       key="servers", style="vscode"),
        "opencode": dict(label="OpenCode", found=have("opencode") or (xdg / "opencode").exists(),
                         json=xdg / "opencode" / "opencode.json", key="mcp", style="opencode",
                         note="reads skills from ~/.claude/skills"),
        "agents": dict(label="Agent Skills folder", found=(home / ".agents").exists(),
                       skills=home / ".agents" / "skills"),
    }


def launcher(wrap):
    """(command, args) for a launcher file. On Windows a .cmd launcher starts through cmd."""
    return ("cmd", ["/c", wrap]) if WINDOWS and wrap.lower().endswith(".cmd") else (wrap, [])


def mcp_entry(style, cmd, argv):
    if style == "vscode":
        return {"type": "stdio", "command": cmd, "args": argv}
    if style == "opencode":
        return {"type": "local", "command": [cmd] + argv, "enabled": True}
    if style == "gemini":
        return {"command": cmd, "args": argv, "timeout": 30000}
    return {"command": cmd, "args": argv}


def _shell_line(cmd, argv):
    return " ".join(f'"{a}"' if " " in a else a for a in [cmd, *argv])


def claude_code_mcp(servers, args, home):
    """servers: [(name, command, args)]. One `claude mcp list` for all of them."""
    if not have("claude"):
        for name, cmd, argv in servers:
            warn("Claude Code: the `claude` command is not on PATH; to add the connector run:  "
                 f"claude mcp add --scope user {name} -- {_shell_line(cmd, argv)}")
        return
    def run(*a):
        return subprocess.run(["claude", "mcp", *a], cwd=home, capture_output=True, text=True, timeout=120)
    try:
        listing = run("list").stdout or ""
        for name, cmd, argv in servers:
            listed = re.search(rf"(?m)^{re.escape(name)}:", listing) is not None
            if args.remove:
                if not listed: ok(f"Claude Code: no {name} connector")
                elif args.check: warn(f"Claude Code: {name} connector would be removed")
                else:
                    run("remove", "--scope", "user", name); done(f"Claude Code: {name} connector removed")
            elif listed: ok(f"Claude Code: {name} connector registered")
            elif args.check: miss(f"Claude Code: {name} connector")
            else:
                r = run("add", "--scope", "user", name, "--", cmd, *argv)
                (done if r.returncode == 0 else warn)(
                    f"Claude Code: {name} connector (user scope)" if r.returncode == 0 else
                    f"Claude Code: run  claude mcp add --scope user {name} -- {_shell_line(cmd, argv)}")
    except (OSError, subprocess.SubprocessError) as e:
        warn(f"Claude Code: could not run `claude mcp` ({e})")


def _toml_str(v):
    return f"'{v}'" if "'" not in v else json.dumps(v)   # TOML literal string: no escaping of \ needed


def codex_mcp(name, cmd, argv, args, home):
    cfg = home / ".codex" / "config.toml"
    text = cfg.read_text(encoding="utf-8") if cfg.exists() else ""
    block = re.compile(rf"(?ms)^\[mcp_servers\.{re.escape(name)}\]\n.*?(?=^\[|\Z)")
    present = block.search(text) is not None
    if args.remove:
        if not present: ok(f"Codex: no {name} connector")
        elif args.check: warn(f"Codex: {name} connector would be removed")
        else:
            backup(cfg); cfg.write_text(block.sub("", text).rstrip() + "\n", encoding="utf-8")
            done(f"Codex: {name} connector removed from {cfg}")
        return
    if present:
        ok(f"Codex: {name} connector in {cfg}"); return
    if args.check:
        miss(f"Codex: {name} connector in {cfg}"); return
    cfg.parent.mkdir(parents=True, exist_ok=True); backup(cfg)
    extra = f"args = [{', '.join(_toml_str(a) for a in argv)}]\n" if argv else ""
    with cfg.open("a", encoding="utf-8") as f:
        f.write(("\n" if text and not text.endswith("\n") else "")
                + f"\n[mcp_servers.{name}]\ncommand = {_toml_str(cmd)}\n{extra}startup_timeout_sec = 60\n")
    done(f"Codex: {name} connector in {cfg}")


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="only report, change nothing")
    ap.add_argument("--list", action="store_true", help="list the apps and whether they were found")
    ap.add_argument("--all", action="store_true", help="also set up apps that were not found")
    ap.add_argument("--only", default="", help="comma-separated app names (see --list)")
    ap.add_argument("--remove", action="store_true", help="take the skill and the connectors out again")
    ap.add_argument("--skill", default=None, help="the elkana-generate folder (default: next to this script)")
    ap.add_argument("--layerling-dir", default=None, help="Layerling source folder (for its MCP skill)")
    ap.add_argument("--wrap", default=None, help="the layerling MCP launcher (default: from ~/.elkana/config.json)")
    ap.add_argument("--uvx", default=None, help="uvx, which runs the Blender connector (default: from ~/.elkana/config.json)")
    ap.add_argument("--no-blender", action="store_true", help="leave the Blender connector out")
    ap.add_argument("--home", default=None, help=argparse.SUPPRESS)  # for testing
    args = ap.parse_args()

    home = pathlib.Path(args.home).expanduser() if args.home else pathlib.Path.home()
    skill = pathlib.Path(args.skill) if args.skill else pathlib.Path(__file__).resolve().parent.parent
    cfg, _ = load_json(pathlib.Path(os.environ.get("ELKANA_HOME", home / ".elkana")) / "config.json")
    paths = (cfg or {}).get("paths", {})
    wrap = args.wrap or paths.get("layerling_mcp") or ""
    ldir = args.layerling_dir or paths.get("layerling_dir") or ""
    lskill = pathlib.Path(ldir) / "docs" / "skills" / LAYERLING_SKILL if ldir else None
    if lskill is not None and not lskill.exists():
        lskill = None
    if wrap and not pathlib.Path(wrap).exists():
        warn(f"the Layerling connector launcher {wrap} does not exist (yet); apps will fail to start it")
    servers = [("layerling", *launcher(wrap))] if wrap else []
    # Blender connector: only once setup_blender.py found Blender and uv (paths.blender and paths.uvx).
    uvx = args.uvx or (paths.get("uvx") if paths.get("blender") else "") or ""
    if uvx and not args.no_blender:
        servers.append(("blender", uvx, [BLENDER_MCP]))
    if args.remove:   # take both out by name, whatever their launchers are
        servers = [(n, c, a) for n, c, a in servers] + [(n, "", []) for n in ("layerling", "blender")
                                                        if n not in {s[0] for s in servers}]

    table = clients(home)
    if args.list:
        for k, c in table.items():
            print(f"{k:15} {c['label']:24} {'found' if c['found'] else 'not found'}")
        return 0
    only = {s.strip() for s in args.only.split(",") if s.strip()}
    unknown = only - set(table)
    if unknown:
        print(f"unknown app(s): {', '.join(sorted(unknown))}. Known: {', '.join(table)}"); return 1

    print(f"AI apps  ({'remove' if args.remove else 'check' if args.check else 'register'}; "
          f"skill {skill}; connectors {', '.join(n for n, *_ in servers) or 'none'})")
    for key, c in table.items():
        if only and key not in only:
            continue
        # Claude Code's folder is also where OpenCode and others look for skills: always fill it.
        if not (c["found"] or args.all or key in only or key == "claude-code"):
            skip(f"{c['label']} not found"); continue
        label = c["label"]
        if "skills" in c:
            copy_skill(skill, c["skills"], SKILL_NAME, args, label)
            if lskill or args.remove:
                copy_skill(lskill, c["skills"], LAYERLING_SKILL, args, label)
        if key == "claude-desktop":
            skill_zip(skill, home / ".elkana" / f"{SKILL_NAME}.zip", args, label)
        if not servers:
            continue
        if key == "claude-code":
            claude_code_mcp(servers, args, home)
        for name, cmd, argv in servers:
            if key == "codex":
                codex_mcp(name, cmd, argv, args, home)
            elif "json" in c or "json_many" in c:
                for p in c.get("json_many") or [c["json"]]:
                    json_server(p, c["key"], name, mcp_entry(c["style"], cmd, argv), args, label)
        if c.get("note") and not args.remove:
            ok(f"{label}: {c['note']}")
    if not wrap and not args.remove:
        skip("Layerling connector: Layerling is not installed, so only the skill was added (OpenSCAD still works)")
    if not any(n == "blender" for n, *_ in servers) and not args.remove:
        skip("Blender connector: Blender or uv is not set up (clickers then sculpt in Blender without a live window, or with the kit)")

    if MISSING:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
