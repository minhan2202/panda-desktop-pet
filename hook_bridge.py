"""Fast Antigravity lifecycle hook bridge for the Panda & Bamboo desktop pet.

Tier 2 upgrades:
- Extracts real context from toolCall.args (filename, toolSummary, query).
- Adds unique `seq` ID for deduplication between HTTP and JSON fallback.
- Emits `event_type` ("task_done", "error", "needs_input", "tool", "thinking")
  so the pet can play optional cozy SFX, burst confetti, and track daily stats.
- Only writes pet_state.json when the HTTP push fails (no double updates!).
"""

import json
import os
import random
import sys
import time
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATE_FILE = os.path.join(BASE_DIR, "pet_state.json")
URL = "http://127.0.0.1:47821/state"

SESSION_MSGS = [
    "Xin chào phiên mới~ 🎋",
    "Gấu trúc đã sẵn sàng! ✨",
    "Hôm nay code vui nhé~",
]

THINK_START_MSGS = [
    "Hmm để nghĩ xíu nha~ 🤔",
    "Đang vận công suy nghĩ...",
    "Chờ gấu trúc nảy số nhé!",
    "Để xem nào~ ✨",
]

THINK_CONT_MSGS = [
    "Sắp ra rồi nè~",
    "Đang ghép mảnh ghép cuối!",
    "Gần xong ý tưởng rồi!",
    "Đang tổng hợp lại nha~",
]

ERROR_MSGS = [
    "Úi, có lỗi kìa! 😱",
    "Ơ vấp cục đá rồi!",
    "Báo động đỏ! Để sửa ngay!",
]

DONE_MSGS = [
    "Xong rồi nè! Yeah! 🎉",
    "Hoàn thành xuất sắc! 🎋",
    "Mượt như nhung luôn~ ✨",
    "Xong rồi, cho xin cọng tre!",
    "Ez game nha bạn ơi! 😎",
]

CANCEL_MSGS = [
    "Oke nghỉ tay xíu nha~",
    "Đã dừng theo ý bạn!",
]


def _shorten(text: str, limit: int = 28) -> str:
    text = " ".join(str(text or "").split())
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def _basename_from_args(args: dict) -> str:
    for key in ("Path", "path", "TargetFile", "file_path", "filename"):
        val = args.get(key)
        if isinstance(val, str) and val.strip():
            return _shorten(os.path.basename(val.strip()), 24)
    return ""


def _tool_mood_and_message(tool_name: str, args: dict):
    t = tool_name.lower()

    if t in ("write_file", "create_file"):
        fname = _basename_from_args(args)
        msg = f"Đang tạo {fname} ✨" if fname else random.choice([
            "Đang tạo file mới nè! 💻",
            "Lạch cạch viết file~",
        ])
        return "coding", msg, "tool"

    if t in ("edit_file", "replace_file_content", "multi_replace_file_content"):
        fname = _basename_from_args(args)
        msg = f"Đang sửa {fname} 💻" if fname else random.choice([
            "Đang gõ code chăm chỉ! 💻",
            "Sửa một xíu cho mượt~",
        ])
        return "coding", msg, "tool"

    if t == "read_file":
        fname = _basename_from_args(args)
        msg = f"Đang đọc {fname} 👀" if fname else "Đang đọc file ngấu nghiến~"
        return "thinking", msg, "tool"

    if t == "run_command":
        summary = args.get("toolSummary") or ""
        if isinstance(summary, str) and summary.strip():
            return "coding", f"Chạy: {_shorten(summary, 24)} 🚀", "tool"
        return "coding", random.choice([
            "Đang bấm chạy lệnh nè!",
            "Chạy thử xem sao nào! 🚀",
        ]), "tool"

    if t == "search_web":
        q = args.get("query") or ""
        if isinstance(q, str) and q.strip():
            return "thinking", f"Tìm: {_shorten(q, 24)}", "tool"
        return "thinking", "Đang lướt web tìm info~", "tool"

    if t == "search_marketplace":
        return "thinking", "Đang dạo chợ plugin~", "tool"

    if t == "invoke_subagent":
        role = args.get("Role") or ""
        msg = f"Gọi { _shorten(role, 22) }! 👋" if role else "Gọi hội bạn ra phụ nè! 👋"
        return "wave", msg, "tool"

    if t == "ask_question":
        return "alert", "Chờ bạn trả lời nè~ 💬", "needs_input"

    label = _shorten(t, 20) if t else "việc"
    return "coding", f"Đang dùng {label} nè!", "tool"


def push_mood(mood: str, message: str = "", duration: float = 0.0, event_type: str = ""):
    payload = {
        "seq": time.time_ns(),
        "mood": mood,
        "message": message,
        "duration": duration,
        "event_type": event_type,
    }
    raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    # Try fast live HTTP push first to avoid double-delivery jitter
    try:
        req = urllib.request.Request(
            URL,
            data=raw,
            headers={"Content-Type": "application/json; charset=utf-8"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=0.18):
            return
    except Exception:
        pass

    # Fallback: write pet_state.json so a newly launched pet can pick it up
    try:
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            f.write(raw.decode("utf-8"))
    except Exception:
        pass


def handle_event(event: dict) -> dict:
    name = str(event.get("hookEventName", "")).strip()

    if name == "SessionStart":
        push_mood("wave", random.choice(SESSION_MSGS), duration=4.5, event_type="session")
        return {}

    if name == "PreInvocation":
        inv = event.get("invocationNum", 0)
        msg = random.choice(THINK_START_MSGS if inv == 0 else THINK_CONT_MSGS)
        push_mood("thinking", msg, duration=0.0, event_type="thinking")
        return {}

    if name == "PreToolUse":
        tool_call = event.get("toolCall") or {}
        tool_name = str(tool_call.get("name", "")).strip()
        args = tool_call.get("args") if isinstance(tool_call.get("args"), dict) else {}
        mood, msg, evt_type = _tool_mood_and_message(tool_name, args)
        push_mood(mood, msg, duration=0.0, event_type=evt_type)
        return {"decision": "allow"}

    if name == "PostToolUse":
        err = str(event.get("error", "") or "").strip()
        if err:
            push_mood("alert", random.choice(ERROR_MSGS), duration=2.8, event_type="error")
        return {}

    if name == "Stop":
        reason = str(event.get("terminationReason", "") or "").strip()
        if reason == "ERROR":
            push_mood("alert", random.choice(ERROR_MSGS), duration=5.0, event_type="error")
        elif reason == "USER_CANCELED":
            push_mood("idle", random.choice(CANCEL_MSGS), duration=3.5, event_type="cancel")
        else:
            push_mood("happy", random.choice(DONE_MSGS), duration=6.0, event_type="task_done")
        return {"decision": "stop"}

    return {}


def main():
    try:
        raw_in = sys.stdin.read()
        event = json.loads(raw_in) if raw_in.strip() else {}
        if not isinstance(event, dict):
            event = {}
    except Exception:
        event = {}

    try:
        result = handle_event(event)
    except Exception:
        name = str(event.get("hookEventName", "")) if isinstance(event, dict) else ""
        if name == "PreToolUse":
            result = {"decision": "allow"}
        elif name == "Stop":
            result = {"decision": "stop"}
        else:
            result = {}

    sys.stdout.write(json.dumps(result, ensure_ascii=False))
    sys.stdout.flush()


if __name__ == "__main__":
    main()
