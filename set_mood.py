"""CLI helper to update the Panda & Bamboo desktop pet mood & speech bubble.

Usage:
    python set_mood.py coding "Đang viết code nè!"
    python set_mood.py happy "Xong rồi!" --duration 5
    python set_mood.py idle
"""

import argparse
import json
import os
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATE_FILE = os.path.join(BASE_DIR, "pet_state.json")
URL = "http://127.0.0.1:47821/state"

VALID_MOODS = [
    "idle",
    "happy",
    "eating",
    "thinking",
    "coding",
    "wave",
    "sleepy",
    "alert",
]


def send_mood(mood: str, message: str = "", duration: float = 0.0):
    payload = {
        "mood": mood,
        "message": message,
        "duration": duration,
    }
    raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    # Always update JSON fallback so even newly launched pets see it
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    # Also notify live HTTP endpoint if running
    try:
        req = urllib.request.Request(
            URL,
            data=raw,
            headers={"Content-Type": "application/json; charset=utf-8"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=1.5) as resp:
            return resp.read().decode("utf-8")
    except Exception:
        return json.dumps({"ok": True, "via": "state_file"})


def main():
    parser = argparse.ArgumentParser(description="Set Panda desktop pet mood.")
    parser.add_argument("mood", choices=VALID_MOODS, help="Mood name")
    parser.add_argument("message", nargs="?", default="", help="Optional speech bubble text")
    parser.add_argument("--duration", type=float, default=0.0, help="Seconds before returning to idle (0 = stay)")
    args = parser.parse_args()
    result = send_mood(args.mood, args.message, args.duration)
    print(result)


if __name__ == "__main__":
    main()
