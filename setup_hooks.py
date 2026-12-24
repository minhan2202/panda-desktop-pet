"""Safely register or remove the `panda-pet-sync` hook in Antigravity's global hooks.json.

Uses the current directory's exact path so anyone cloning this repo anywhere
on Windows gets working real-time Antigravity sync without editing paths manually.
"""

import argparse
import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BRIDGE_PATH = os.path.join(BASE_DIR, "hook_bridge.py")
HOOKS_PATH = os.path.join(os.path.expanduser("~"), ".gemini", "config", "hooks.json")
HOOK_KEY = "panda-pet-sync"


def build_hook_entry() -> dict:
    cmd = f'python "{BRIDGE_PATH}"'
    handler = {"type": "command", "command": cmd, "timeout": 5}
    return {
        "enabled": True,
        "SessionStart": [handler],
        "PreInvocation": [handler],
        "PreToolUse": [{"matcher": "*", "hooks": [handler]}],
        "PostToolUse": [{"matcher": "*", "hooks": [handler]}],
        "Stop": [handler],
    }


def load_hooks() -> dict:
    if not os.path.exists(HOOKS_PATH):
        return {}
    try:
        with open(HOOKS_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_hooks(data: dict):
    os.makedirs(os.path.dirname(HOOKS_PATH), exist_ok=True)
    with open(HOOKS_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def main():
    parser = argparse.ArgumentParser(description="Install/remove Antigravity hooks for Panda Bamboo Pet.")
    parser.add_argument("--remove", action="store_true", help="Remove the panda-pet-sync hook")
    args = parser.parse_args()

    hooks = load_hooks()
    if args.remove:
        if HOOK_KEY in hooks:
            del hooks[HOOK_KEY]
            save_hooks(hooks)
            print(f"Removed '{HOOK_KEY}' from {HOOKS_PATH}")
        else:
            print(f"Hook '{HOOK_KEY}' was not installed.")
    else:
        hooks[HOOK_KEY] = build_hook_entry()
        save_hooks(hooks)
        print(f"Installed '{HOOK_KEY}' in {HOOKS_PATH}")
        print(f"Bridge path: {BRIDGE_PATH}")


if __name__ == "__main__":
    main()
