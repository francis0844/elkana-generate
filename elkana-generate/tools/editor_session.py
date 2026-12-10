"""Claim one canonical design for a chat while it is being edited."""
import argparse
import hashlib
import json
import os
import tempfile
from pathlib import Path

from elkana_config import HOME, design_paths


def claim(action, name, chat):
    source = os.path.normcase(str(design_paths(name)["layerling"].resolve()))
    folder = HOME / "editor-owners"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / hashlib.sha256(source.encode()).hexdigest()
    if action == "claim":
        with tempfile.NamedTemporaryFile(mode="w", dir=folder, delete=False) as temp:
            json.dump({"design": name, "chat": chat}, temp)
        try:
            try:
                os.link(temp.name, path)
            except FileExistsError:
                pass
        finally:
            Path(temp.name).unlink()
    owner = json.loads(path.read_text())
    if owner["chat"] != chat:
        raise SystemExit(f"{name} is reserved by chat {owner['chat']}. Use a different design name or finish that edit.")
    if action == "release":
        path.unlink()
    print(action, name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["claim", "release"])
    parser.add_argument("design")
    parser.add_argument("chat", help="stable conversation ID or UUID kept in this chat")
    args = parser.parse_args()
    claim(args.action, args.design, args.chat)
