"""Floating transparent pixel-art Panda & Bamboo desktop pet for Windows (v2).

Includes Tier 1, 2, and 3 upgrades (zero extra packages — stdlib + Pillow):
- Tier 1: Persistence (config.json + pet_info.json), dedupe (seq), stale
  external-lock auto-unlock (90s), single-instance guard, dynamic speech bubble,
  Windows Startup toggle, Opacity control, Peek Mode (dock to screen edge).
- Tier 2: Context-aware Antigravity hook integration (task_done, error,
  needs_input), optional cozy SFX (winsound), Stats popup, Quick Note bubble.
- Tier 3: Canvas particles (hearts, bamboo crumbs, confetti, zZ), Taskbar
  roaming/walking mode, Tamagotchi XP/Level/Streak, Pomodoro 25/5 timer,
  optional 20-20-20 eye-break reminder.
"""

import ctypes
import datetime
import http.server
import json
import os
import random
import threading
import time
import tkinter as tk
import urllib.request
from tkinter import simpledialog
from PIL import ImageTk

try:
    import winsound
except ImportError:
    winsound = None

from sprites import (
    GRID_H,
    GRID_W,
    TRANSPARENT_HEX,
    build_sprites,
    flatten_for_tk,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATE_FILE = os.path.join(BASE_DIR, "pet_state.json")
INFO_FILE = os.path.join(BASE_DIR, "pet_info.json")
CONFIG_FILE = os.path.join(BASE_DIR, "config.json")
HTTP_PORT = 47821

STARTUP_DIR = os.path.join(
    os.environ.get("APPDATA", ""),
    "Microsoft",
    "Windows",
    "Start Menu",
    "Programs",
    "Startup",
)
STARTUP_VBS = os.path.join(STARTUP_DIR, "PandaBambooPet.vbs")

MOOD_LABELS = {
    "idle": "🌿 Thả trôi (Idle)",
    "happy": "💖 Vui vẻ (Happy)",
    "celebrate": "🎉 Ăn mừng (Celebrate)",
    "eating": "🎋 Ăn tre (Eating)",
    "thinking": "🤔 Đang nghĩ (Thinking)",
    "coding": "💻 Đang code (Coding)",
    "wave": "👋 Vẫy tay (Wave)",
    "sleepy": "😴 Buồn ngủ (Sleepy)",
    "alert": "❗ Chú ý (Alert)",
}

PET_MESSAGES = [
    "Hehe, nhột quá~ 🥰",
    "Sướng xỉu luôn á!",
    "Cố lên bạn ơi, mình cổ vũ!",
    "Cho xin thêm tre đi 🎋",
    "Hôm nay code mượt nhé!",
    "Đang canh màn hình cho bạn~",
    "Thương bạn nhất luôn! 💖",
    "Vuốt nữa đi, đừng dừng~",
]

FEED_MESSAGES = [
    "Ngon quá trời ơi! 😋",
    "Rốp rốp~ đã cái nư! 🎋",
    "Đỉnh của chóp!",
    "Thêm một cọng nữa đi~",
    "Ăn xong có sức code tiếp!",
]

IDLE_CHIRPS = [
    "Uống nước đi bạn ơi~ 💧",
    "Vươn vai xíu cho đỡ mỏi!",
    "Có việc gì cứ gọi mình nha!",
    "Lá tre hôm nay xanh quá 🌿",
    "Cười lên cái nào~ 😊",
    "Còn 100% năng lượng nè! ✨",
]

FRAME_DELAY_MS = {
    "idle": 300,
    "happy": 135,
    "celebrate": 150,
    "eating": 220,
    "thinking": 340,
    "coding": 170,
    "wave": 160,
    "walk_right": 180,
    "walk_left": 180,
    "sleepy": 500,
    "alert": 150,
}

BUBBLE_AREA_H = 74
IDLE_SLEEP_SEC = 240
IDLE_CHIRP_SEC = 55
EXTERNAL_LOCK_TIMEOUT_SEC = 90
EYE_BREAK_SEC = 20 * 60


def play_sfx(kind: str, enabled: bool):
    """Play soft cozy chimes via stdlib winsound on a daemon thread."""
    if not enabled or winsound is None:
        return

    patterns = {
        "pet": [(784, 55), (1046, 70)],
        "feed": [(523, 50), (659, 50), (784, 60)],
        "task_done": [(523, 70), (659, 70), (784, 80), (1046, 120)],
        "needs_input": [(880, 90), (880, 90)],
        "error": [(330, 110), (262, 130)],
        "level_up": [(523, 70), (659, 70), (784, 70), (1046, 90), (1318, 150)],
        "pomodoro": [(659, 90), (784, 90), (1046, 150)],
    }
    seq = patterns.get(kind)
    if not seq:
        return

    def _run():
        for freq, ms in seq:
            try:
                winsound.Beep(freq, ms)
            except Exception:
                break

    threading.Thread(target=_run, daemon=True).start()


def is_startup_enabled() -> bool:
    return os.path.exists(STARTUP_VBS)


def set_startup_enabled(enable: bool) -> bool:
    try:
        if enable:
            os.makedirs(STARTUP_DIR, exist_ok=True)
            pet_script = os.path.join(BASE_DIR, "pet.py")
            vbs = (
                'Set WshShell = CreateObject("WScript.Shell")\r\n'
                f'WshShell.CurrentDirectory = "{BASE_DIR}"\r\n'
                f'WshShell.Run "pythonw.exe ""{pet_script}""", 0, False\r\n'
            )
            with open(STARTUP_VBS, "w", encoding="utf-8") as f:
                f.write(vbs)
        else:
            if os.path.exists(STARTUP_VBS):
                os.remove(STARTUP_VBS)
        return True
    except Exception:
        return False


def ensure_single_instance() -> bool:
    """Return True if we are the only instance; nudge running pet otherwise."""
    try:
        req = urllib.request.Request(
            f"http://127.0.0.1:{HTTP_PORT}/status",
            method="GET",
        )
        with urllib.request.urlopen(req, timeout=0.45) as resp:
            if resp.status == 200:
                payload = json.dumps({
                    "seq": time.time_ns(),
                    "mood": "wave",
                    "message": "Mình đang ở đây nè~ 🐼",
                    "duration": 3.0,
                }, ensure_ascii=False).encode("utf-8")
                nudge = urllib.request.Request(
                    f"http://127.0.0.1:{HTTP_PORT}/state",
                    data=payload,
                    headers={"Content-Type": "application/json; charset=utf-8"},
                    method="POST",
                )
                try:
                    urllib.request.urlopen(nudge, timeout=0.4)
                except Exception:
                    pass
                return False
    except Exception:
        pass
    return True


def today_str() -> str:
    return datetime.date.today().isoformat()


class PandaPetApp:
    def __init__(self, root: tk.Tk):
        self.root = root

        # Load persisted settings & stats
        self.config = self._load_config()
        self.scale = float(self.config.get("scale", 1.0))
        self.always_on_top = bool(self.config.get("always_on_top", True))
        self.show_bubbles = bool(self.config.get("show_bubbles", True))
        self.auto_sleep = bool(self.config.get("auto_sleep", True))
        self.sound_enabled = bool(self.config.get("sound_enabled", True))
        self.roam_enabled = bool(self.config.get("roam_enabled", True))
        self.eye_break_enabled = bool(self.config.get("eye_break_enabled", False))
        self.opacity = float(self.config.get("opacity", 1.0))

        self.stats = self._load_info()
        self._roll_daily_stats_and_streak()

        # Runtime mood state
        self.mood = "idle"
        self.mood_override_until = 0.0
        self.external_lock = False
        self.external_lock_since = 0.0
        self.frame_idx = 0
        self.last_interaction = time.time()
        self.last_chirp = time.time()
        self.last_eye_break = time.time()
        self.last_roam_start = time.time()
        self.last_seq = 0

        # Roaming state
        self.roam_dir = 0  # -1 left, +1 right, 0 stopped
        self.roam_until = 0.0

        # Pomodoro state
        self.pomodoro_end = 0.0
        self.pomodoro_kind = ""  # "focus" or "break"
        self.pomodoro_minutes = 0

        # Speech bubble & particles
        self.bubble_text = ""
        self.bubble_until = 0.0
        self.particles = []

        # Drag tracking
        self.drag_start_x = 0
        self.drag_start_y = 0
        self.win_start_x = 0
        self.win_start_y = 0
        self.dragging = False
        self.moved_during_drag = False

        # External sync
        self.last_state_mtime = 0.0
        self._pending_external = None
        self._lock = threading.Lock()
        self.stats_win = None

        # Sprites
        self.raw_sprites = build_sprites()
        self.tk_sprites = {}
        self._rebuild_tk_sprites()

        # Configure transparent always-on-top borderless window
        self.root.title("Panda Bamboo Pet")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", self.always_on_top)
        try:
            self.root.attributes("-alpha", self.opacity)
        except tk.TclError:
            pass
        self.root.configure(bg=TRANSPARENT_HEX)
        try:
            self.root.attributes("-transparentcolor", TRANSPARENT_HEX)
        except tk.TclError:
            pass

        self.canvas = tk.Canvas(
            self.root,
            bg=TRANSPARENT_HEX,
            highlightthickness=0,
            bd=0,
        )
        self.canvas.pack()

        self.bubble_bg_item = None
        self.bubble_tail_item = None
        self.bubble_tail_mask = None
        self.bubble_text_item = None
        self.sprite_item = None

        self._resize_window(reposition=True, use_saved=True)
        self._build_menu()
        self._bind_events()

        self._start_http_server()

        # Friendly startup greeting
        lvl = self.stats["level"]
        streak = self.stats["streak_days"]
        greet = f"Chào ngày mới! Lv.{lvl} • Streak {streak}🔥"
        self.set_mood("wave", message=greet, duration=4.0, source="startup")
        self._save_info()

        # Start loops
        self._animate()
        self._animate_particles()
        self._poll_external()
        self._tick_timers()

    # ------------------------------------------------------------------
    # Persistence (config.json & pet_info.json)
    # ------------------------------------------------------------------
    def _load_config(self) -> dict:
        defaults = {
            "scale": 1.0,
            "always_on_top": True,
            "show_bubbles": True,
            "auto_sleep": True,
            "sound_enabled": True,
            "roam_enabled": True,
            "eye_break_enabled": False,
            "opacity": 1.0,
            "x": None,
            "y": None,
        }
        try:
            if os.path.exists(CONFIG_FILE):
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    defaults.update(data)
        except Exception:
            pass
        return defaults

    def _save_config(self):
        try:
            self.config.update({
                "scale": self.scale,
                "always_on_top": self.always_on_top,
                "show_bubbles": self.show_bubbles,
                "auto_sleep": self.auto_sleep,
                "sound_enabled": self.sound_enabled,
                "roam_enabled": self.roam_enabled,
                "eye_break_enabled": self.eye_break_enabled,
                "opacity": self.opacity,
                "x": self.root.winfo_x(),
                "y": self.root.winfo_y(),
            })
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(self.config, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def _load_info(self) -> dict:
        defaults = {
            "pet_count": 0,
            "feed_count": 0,
            "xp": 0,
            "level": 1,
            "streak_days": 1,
            "last_active_date": today_str(),
            "stats_date": today_str(),
            "tasks_done_today": 0,
            "errors_today": 0,
            "focus_minutes_today": 0,
        }
        try:
            if os.path.exists(INFO_FILE):
                with open(INFO_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    for k in defaults:
                        if k in data:
                            defaults[k] = data[k]
        except Exception:
            pass
        return defaults

    def _roll_daily_stats_and_streak(self):
        today = today_str()
        last = self.stats.get("last_active_date", today)
        if last != today:
            try:
                last_dt = datetime.date.fromisoformat(last)
                diff = (datetime.date.today() - last_dt).days
                if diff == 1:
                    self.stats["streak_days"] = int(self.stats.get("streak_days", 0)) + 1
                elif diff > 1:
                    self.stats["streak_days"] = 1
            except Exception:
                self.stats["streak_days"] = 1
            self.stats["last_active_date"] = today

        if self.stats.get("stats_date") != today:
            self.stats["stats_date"] = today
            self.stats["tasks_done_today"] = 0
            self.stats["errors_today"] = 0
            self.stats["focus_minutes_today"] = 0

    def _save_info(self):
        try:
            payload = dict(self.stats)
            payload.update({
                "mood": self.mood,
                "last_interaction": self.last_interaction,
                "http_port": HTTP_PORT,
            })
            with open(INFO_FILE, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def _add_xp(self, amount: int, reason: str = ""):
        self.stats["xp"] = int(self.stats.get("xp", 0)) + amount
        leveled = False
        while self.stats["xp"] >= 100:
            self.stats["xp"] -= 100
            self.stats["level"] = int(self.stats.get("level", 1)) + 1
            leveled = True
        self._save_info()
        if leveled:
            lvl = self.stats["level"]
            play_sfx("level_up", self.sound_enabled)
            self._spawn_particles("confetti", count=14)
            self.set_mood("celebrate", message=f"Lên Level {lvl} rồi! 🎉✨", duration=4.5, source="levelup")

    # ------------------------------------------------------------------
    # Sprites & Window Geometry
    # ------------------------------------------------------------------
    def _rebuild_tk_sprites(self):
        self.tk_sprites = {}
        for mood, frames in self.raw_sprites.items():
            self.tk_sprites[mood] = [
                ImageTk.PhotoImage(flatten_for_tk(frame, scale=self.scale))
                for frame in frames
            ]

    def _canvas_size(self):
        sprite_w = int(round(GRID_W * self.scale))
        sprite_h = int(round(GRID_H * self.scale))
        canvas_w = max(sprite_w + 48, 210)
        canvas_h = sprite_h + BUBBLE_AREA_H + 10
        return canvas_w, canvas_h, sprite_w, sprite_h

    def _clamp_pos(self, x, y, w, h):
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = max(0, min(int(x), max(0, sw - w)))
        y = max(0, min(int(y), max(0, sh - h)))
        return x, y

    def _resize_window(self, reposition=False, use_saved=False):
        canvas_w, canvas_h, sprite_w, sprite_h = self._canvas_size()
        self.canvas.config(width=canvas_w, height=canvas_h)

        if reposition:
            sx = self.config.get("x")
            sy = self.config.get("y")
            if use_saved and sx is not None and sy is not None:
                x, y = self._clamp_pos(sx, sy, canvas_w, canvas_h)
            else:
                sw = self.root.winfo_screenwidth()
                sh = self.root.winfo_screenheight()
                x = sw - canvas_w - 28
                y = sh - canvas_h - 68
        else:
            x, y = self._clamp_pos(self.root.winfo_x(), self.root.winfo_y(), canvas_w, canvas_h)

        self.root.geometry(f"{canvas_w}x{canvas_h}+{x}+{y}")

        cx = canvas_w // 2
        cy = BUBBLE_AREA_H + sprite_h // 2
        first_img = self.tk_sprites.get(self.mood, self.tk_sprites["idle"])[0]
        if self.sprite_item is None:
            self.sprite_item = self.canvas.create_image(cx, cy, image=first_img)
        else:
            self.canvas.coords(self.sprite_item, cx, cy)
            self.canvas.itemconfig(self.sprite_item, image=first_img)

        self._render_bubble()

    # ------------------------------------------------------------------
    # Menu & Events
    # ------------------------------------------------------------------
    def _build_menu(self):
        self.menu = tk.Menu(self.root, tearoff=0)

        self.menu.add_command(label="📊 Thống kê & Cấp độ", command=self._open_stats_window)
        self.menu.add_command(label="📝 Ghi chú / Đổi câu nói", command=self._quick_note)
        self.menu.add_command(label="Cho ăn tre 🎋 (+10 XP)", command=self._feed)
        self.menu.add_separator()

        mood_menu = tk.Menu(self.menu, tearoff=0)
        for key, label in MOOD_LABELS.items():
            mood_menu.add_command(
                label=label,
                command=lambda m=key: self.set_mood(m, duration=0, source="menu"),
            )
        self.menu.add_cascade(label="Trạng thái (Mood)", menu=mood_menu)

        pomo_menu = tk.Menu(self.menu, tearoff=0)
        pomo_menu.add_command(label="🔥 Tập trung 25 phút", command=lambda: self._start_pomodoro("focus", 25))
        pomo_menu.add_command(label="☕ Nghỉ ngắn 5 phút", command=lambda: self._start_pomodoro("break", 5))
        pomo_menu.add_command(label="⏹ Hủy hẹn giờ", command=self._cancel_pomodoro)
        self.menu.add_cascade(label="🍅 Pomodoro / Hẹn giờ", menu=pomo_menu)

        size_menu = tk.Menu(self.menu, tearoff=0)
        for sc, label in [(0.75, "Nhỏ (120px)"), (1.0, "Vừa (160px)"), (1.25, "Lớn (200px)")]:
            size_menu.add_command(label=label, command=lambda s=sc: self._set_scale(s))
        self.menu.add_cascade(label="Kích thước", menu=size_menu)

        op_menu = tk.Menu(self.menu, tearoff=0)
        for val, label in [(1.0, "100% (Rõ nét)"), (0.85, "85% (Mờ nhẹ)"), (0.7, "70% (Mờ nhiều)")]:
            op_menu.add_command(label=label, command=lambda v=val: self._set_opacity(v))
        self.menu.add_cascade(label="Độ mờ (Opacity)", menu=op_menu)

        self.menu.add_command(label="📌 Gắn mép màn hình (Peek)", command=self._snap_to_edge)
        self.menu.add_separator()

        self.topmost_var = tk.BooleanVar(value=self.always_on_top)
        self.menu.add_checkbutton(label="Luôn nổi (Always on top)", variable=self.topmost_var, command=self._toggle_topmost)

        self.bubble_var = tk.BooleanVar(value=self.show_bubbles)
        self.menu.add_checkbutton(label="Hiện bong bóng chat", variable=self.bubble_var, command=self._toggle_bubbles)

        self.sound_var = tk.BooleanVar(value=self.sound_enabled)
        self.menu.add_checkbutton(label="Âm thanh dễ thương (SFX)", variable=self.sound_var, command=self._toggle_sound)

        self.roam_var = tk.BooleanVar(value=self.roam_enabled)
        self.menu.add_checkbutton(label="Tự đi dạo khi rảnh", variable=self.roam_var, command=self._toggle_roam)

        self.sleep_var = tk.BooleanVar(value=self.auto_sleep)
        self.menu.add_checkbutton(label="Tự ngủ khi rảnh", variable=self.sleep_var, command=self._toggle_auto_sleep)

        self.eye_var = tk.BooleanVar(value=self.eye_break_enabled)
        self.menu.add_checkbutton(label="Nhắc nghỉ mắt (20-20-20)", variable=self.eye_var, command=self._toggle_eye_break)

        self.startup_var = tk.BooleanVar(value=is_startup_enabled())
        self.menu.add_checkbutton(label="Khởi động cùng Windows", variable=self.startup_var, command=self._toggle_startup)

        self.menu.add_separator()
        self.menu.add_command(label="Thoát", command=self._quit)

    def _bind_events(self):
        self.canvas.bind("<ButtonPress-1>", self._on_press)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.canvas.bind("<Double-Button-1>", self._on_double_click)
        self.canvas.bind("<Button-3>", self._on_right_click)

    def _on_press(self, event):
        self.dragging = True
        self.moved_during_drag = False
        self.roam_dir = 0
        self.drag_start_x = event.x_root
        self.drag_start_y = event.y_root
        self.win_start_x = self.root.winfo_x()
        self.win_start_y = self.root.winfo_y()

    def _on_drag(self, event):
        if not self.dragging:
            return
        dx = event.x_root - self.drag_start_x
        dy = event.y_root - self.drag_start_y
        if abs(dx) > 4 or abs(dy) > 4:
            self.moved_during_drag = True
        self.root.geometry(f"+{self.win_start_x + dx}+{self.win_start_y + dy}")

    def _on_release(self, _event):
        was_click = self.dragging and not self.moved_during_drag
        was_drag = self.dragging and self.moved_during_drag
        self.dragging = False
        if was_drag:
            self._save_config()
        elif was_click:
            self._pet()

    def _on_double_click(self, _event):
        self._feed()

    def _on_right_click(self, event):
        self.startup_var.set(is_startup_enabled())
        try:
            self.menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.menu.grab_release()

    # ------------------------------------------------------------------
    # Interactions & Actions
    # ------------------------------------------------------------------
    def _pet(self):
        self.stats["pet_count"] = int(self.stats.get("pet_count", 0)) + 1
        self.last_interaction = time.time()
        self.last_chirp = time.time()
        self.roam_dir = 0
        play_sfx("pet", self.sound_enabled)
        self._spawn_particles("heart", count=4)
        pc = self.stats["pet_count"]
        if pc % 5 == 0:
            msg = f"Được xoa {pc} lần rồi, sướng xỉu! 🥰"
        else:
            msg = random.choice(PET_MESSAGES)
        self.set_mood("happy", message=msg, duration=3.0, source="pet")
        self._add_xp(5, "pet")

    def _feed(self):
        self.stats["feed_count"] = int(self.stats.get("feed_count", 0)) + 1
        self.last_interaction = time.time()
        self.last_chirp = time.time()
        self.roam_dir = 0
        play_sfx("feed", self.sound_enabled)
        self._spawn_particles("bamboo", count=5)
        fc = self.stats["feed_count"]
        if fc % 3 == 0:
            msg = f"No căng bụng với {fc} cọng tre! 🎋"
        else:
            msg = random.choice(FEED_MESSAGES)
        self.set_mood("eating", message=msg, duration=3.8, source="feed")
        self._add_xp(10, "feed")

    def _quick_note(self):
        text = simpledialog.askstring(
            "Ghi chú cho Gấu trúc",
            "Nhập câu muốn bé hiển thị:",
            parent=self.root,
        )
        if text and text.strip():
            self.set_mood("wave", message=text.strip(), duration=10.0, source="note")

    def _start_pomodoro(self, kind: str, minutes: int):
        self.pomodoro_kind = kind
        self.pomodoro_minutes = minutes
        self.pomodoro_end = time.time() + minutes * 60
        self.last_interaction = time.time()
        self.roam_dir = 0
        if kind == "focus":
            play_sfx("pet", self.sound_enabled)
            self.set_mood("coding", message=f"Tập trung {minutes} phút nha! 🔥", duration=0, source="pomodoro")
        else:
            play_sfx("feed", self.sound_enabled)
            self.set_mood("eating", message=f"Nghỉ ngơi {minutes} phút thôi~ ☕", duration=0, source="pomodoro")

    def _cancel_pomodoro(self):
        if self.pomodoro_end > 0:
            self.pomodoro_end = 0.0
            self.pomodoro_kind = ""
            self.set_mood("idle", message="Đã hủy hẹn giờ nha~", duration=3.0, source="pomodoro")

    def _snap_to_edge(self):
        canvas_w, canvas_h, _, _ = self._canvas_size()
        sw = self.root.winfo_screenwidth()
        x = self.root.winfo_x()
        y = self.root.winfo_y()
        target_x = 6 if (x + canvas_w // 2) < (sw // 2) else (sw - canvas_w - 6)
        x, y = self._clamp_pos(target_x, y, canvas_w, canvas_h)
        self.root.geometry(f"+{x}+{y}")
        self._save_config()
        self.show_bubble("Đã nép sát mép~ 📌", duration=2.5)

    def _set_scale(self, new_scale: float):
        if new_scale == self.scale:
            return
        self.scale = new_scale
        self._rebuild_tk_sprites()
        self._resize_window(reposition=False)
        self._save_config()

    def _set_opacity(self, value: float):
        self.opacity = value
        try:
            self.root.attributes("-alpha", self.opacity)
        except tk.TclError:
            pass
        self._save_config()

    def _toggle_topmost(self):
        self.always_on_top = bool(self.topmost_var.get())
        self.root.attributes("-topmost", self.always_on_top)
        self._save_config()

    def _toggle_bubbles(self):
        self.show_bubbles = bool(self.bubble_var.get())
        self._render_bubble()
        self._save_config()

    def _toggle_sound(self):
        self.sound_enabled = bool(self.sound_var.get())
        if self.sound_enabled:
            play_sfx("pet", True)
        self._save_config()

    def _toggle_roam(self):
        self.roam_enabled = bool(self.roam_var.get())
        if not self.roam_enabled:
            self.roam_dir = 0
        self._save_config()

    def _toggle_auto_sleep(self):
        self.auto_sleep = bool(self.sleep_var.get())
        self._save_config()

    def _toggle_eye_break(self):
        self.eye_break_enabled = bool(self.eye_var.get())
        self.last_eye_break = time.time()
        self._save_config()

    def _toggle_startup(self):
        want = bool(self.startup_var.get())
        ok = set_startup_enabled(want)
        if ok:
            msg = "Sẽ tự mở cùng Windows! ✨" if want else "Đã tắt tự khởi động~"
            self.show_bubble(msg, duration=3.0)
        else:
            self.startup_var.set(is_startup_enabled())

    def _open_stats_window(self):
        if self.stats_win is not None and self.stats_win.winfo_exists():
            self.stats_win.lift()
            return

        win = tk.Toplevel(self.root)
        self.stats_win = win
        win.title("Thống kê Gấu trúc 🐼")
        win.attributes("-topmost", True)
        win.configure(bg="#fffdf7")
        win.resizable(False, False)

        xp = int(self.stats.get("xp", 0))
        lvl = int(self.stats.get("level", 1))
        streak = int(self.stats.get("streak_days", 1))

        tk.Label(
            win,
            text=f"🐼 Panda Bamboo — Lv.{lvl}",
            font=("Segoe UI", 12, "bold"),
            bg="#fffdf7",
            fg="#241d1c",
        ).pack(padx=18, pady=(14, 6))

        # XP progress bar
        bar = tk.Canvas(win, width=220, height=16, bg="#e8e1d3", highlightthickness=1, highlightbackground="#241d1c")
        bar.pack(padx=18, pady=(0, 4))
        fill_w = int(220 * min(100, xp) / 100)
        if fill_w > 0:
            bar.create_rectangle(0, 0, fill_w, 16, fill="#74c349", outline="")
        tk.Label(win, text=f"XP: {xp}/100  •  Streak: {streak} ngày 🔥", font=("Segoe UI", 9), bg="#fffdf7", fg="#4a4149").pack()

        lines = [
            f"💖 Xoa đầu: {self.stats.get('pet_count', 0)} lần",
            f"🎋 Ăn tre: {self.stats.get('feed_count', 0)} cọng",
            f"🚀 Task xong hôm nay: {self.stats.get('tasks_done_today', 0)}",
            f"⚠ Lỗi gặp hôm nay: {self.stats.get('errors_today', 0)}",
            f"🍅 Tập trung hôm nay: {self.stats.get('focus_minutes_today', 0)} phút",
        ]
        if self.pomodoro_end > time.time():
            rem = int(self.pomodoro_end - time.time())
            mm, ss = divmod(rem, 60)
            label = "Tập trung" if self.pomodoro_kind == "focus" else "Nghỉ ngắn"
            lines.append(f"⏳ Pomodoro ({label}): {mm:02d}:{ss:02d}")

        body = tk.Label(
            win,
            text="\n".join(lines),
            justify="left",
            font=("Segoe UI", 9),
            bg="#fffdf7",
            fg="#241d1c",
        )
        body.pack(padx=18, pady=(10, 12), anchor="w")

        tk.Button(win, text="Đóng", command=win.destroy, bg="#74c349", fg="#ffffff", relief="flat", padx=16, pady=4).pack(pady=(0, 12))

    def _quit(self):
        self._save_config()
        self._save_info()
        self.root.destroy()

    # ------------------------------------------------------------------
    # Mood, Bubble & Particles
    # ------------------------------------------------------------------
    def set_mood(self, mood: str, message: str = "", duration: float = 0.0, source: str = "external"):
        if mood not in self.tk_sprites:
            return
        self.mood = mood
        self.frame_idx = 0
        self.last_interaction = time.time()

        if duration and duration > 0:
            self.mood_override_until = time.time() + float(duration)
            self.external_lock = False
            self.external_lock_since = 0.0
        else:
            self.mood_override_until = 0.0
            self.external_lock = (source in ("external", "menu", "pomodoro") and mood != "idle")
            self.external_lock_since = time.time() if self.external_lock else 0.0

        if message:
            self.show_bubble(message, duration=max(duration, 4.2))
        elif source == "external":
            self.bubble_text = ""
            self.bubble_until = 0.0
            self._render_bubble()

        self._draw_current_frame()
        self._save_info()

    def show_bubble(self, text: str, duration: float = 3.8):
        self.bubble_text = text
        self.bubble_until = time.time() + duration
        self._render_bubble()

    def _clear_bubble_items(self):
        for item in (self.bubble_bg_item, self.bubble_tail_item, self.bubble_tail_mask, self.bubble_text_item):
            if item is not None:
                self.canvas.delete(item)
        self.bubble_bg_item = None
        self.bubble_tail_item = None
        self.bubble_tail_mask = None
        self.bubble_text_item = None

    def _render_bubble(self):
        self._clear_bubble_items()
        if not self.show_bubbles or not self.bubble_text:
            return
        if time.time() > self.bubble_until:
            self.bubble_text = ""
            return

        canvas_w, _, _, _ = self._canvas_size()
        cx = canvas_w // 2
        text_y = 32

        self.bubble_text_item = self.canvas.create_text(
            cx,
            text_y,
            text=self.bubble_text,
            fill="#241d1c",
            font=("Segoe UI", 9, "bold"),
            width=canvas_w - 22,
            justify="center",
        )
        bbox = self.canvas.bbox(self.bubble_text_item)
        if not bbox:
            return
        pad_x, pad_y = 9, 5
        x0 = max(3, bbox[0] - pad_x)
        y0 = max(3, bbox[1] - pad_y)
        x1 = min(canvas_w - 3, bbox[2] + pad_x)
        y1 = min(BUBBLE_AREA_H - 8, bbox[3] + pad_y)

        self.bubble_bg_item = self.canvas.create_rectangle(
            x0, y0, x1, y1,
            fill="#fffdf7",
            outline="#241d1c",
            width=2,
        )
        self.bubble_tail_item = self.canvas.create_polygon(
            cx - 5, y1,
            cx + 5, y1,
            cx, y1 + 7,
            fill="#fffdf7",
            outline="#241d1c",
            width=2,
        )
        self.bubble_tail_mask = self.canvas.create_line(cx - 4, y1, cx + 4, y1, fill="#fffdf7", width=2)
        self.canvas.tag_raise(self.bubble_text_item)

    def _spawn_particles(self, kind: str, count: int = 4):
        canvas_w, canvas_h, _, sprite_h = self._canvas_size()
        base_x = canvas_w // 2
        base_y = BUBBLE_AREA_H + int(sprite_h * 0.38)
        for _ in range(count):
            if kind == "heart":
                ch = "♥"
                color = random.choice(["#ff6b8b", "#ff8fab", "#f472b6"])
                dx = random.uniform(-1.0, 1.0)
                dy = random.uniform(-2.6, -1.6)
                life = random.randint(14, 22)
                font = ("Segoe UI", random.randint(11, 14), "bold")
            elif kind == "bamboo":
                ch = random.choice(["✦", "•", "●"])
                color = random.choice(["#65a844", "#8fd14f", "#3f7a38"])
                dx = random.uniform(-1.8, 1.8)
                dy = random.uniform(-1.8, -0.4)
                life = random.randint(12, 18)
                font = ("Segoe UI", random.randint(9, 12), "bold")
            elif kind == "confetti":
                ch = random.choice(["★", "✦", "●", "◆"])
                color = random.choice(["#ff6b8b", "#ffd452", "#6cc8f5", "#8fd14f", "#a78bfa"])
                dx = random.uniform(-2.8, 2.8)
                dy = random.uniform(-3.2, -1.2)
                life = random.randint(16, 26)
                font = ("Segoe UI", random.randint(10, 13), "bold")
            else:  # zzz
                ch = random.choice(["z", "Z"])
                color = "#5c8cda"
                dx = random.uniform(0.3, 0.9)
                dy = random.uniform(-1.5, -0.9)
                life = random.randint(18, 26)
                font = ("Segoe UI", random.randint(10, 13), "bold")

            px = base_x + random.randint(-36, 36)
            py = base_y + random.randint(-12, 12)
            item = self.canvas.create_text(px, py, text=ch, fill=color, font=font)
            self.particles.append([item, dx, dy, life])

    def _animate_particles(self):
        alive = []
        for p in self.particles:
            item, dx, dy, life = p
            life -= 1
            if life <= 0:
                self.canvas.delete(item)
            else:
                self.canvas.move(item, dx, dy)
                p[3] = life
                alive.append(p)
        self.particles = alive
        self.root.after(60, self._animate_particles)

    # ------------------------------------------------------------------
    # Animation, Roaming, Timers
    # ------------------------------------------------------------------
    def _draw_current_frame(self):
        frames = self.tk_sprites.get(self.mood) or self.tk_sprites["idle"]
        img = frames[self.frame_idx % len(frames)]
        self.canvas.itemconfig(self.sprite_item, image=img)

    def _animate(self):
        now = time.time()

        # Release stale external lock so pet doesn't get stuck forever if a session crashes
        if self.external_lock and self.pomodoro_end == 0 and self.external_lock_since:
            if (now - self.external_lock_since) > EXTERNAL_LOCK_TIMEOUT_SEC:
                self.external_lock = False
                self.external_lock_since = 0.0
                self.mood = "idle"
                self.frame_idx = 0

        # Revert temporary mood back to idle
        if self.mood_override_until and now >= self.mood_override_until:
            self.mood_override_until = 0.0
            self.mood = "idle"
            self.frame_idx = 0

        # Stop roaming when timer expires
        if self.roam_dir != 0 and now >= self.roam_until:
            self.roam_dir = 0
            if self.mood in ("walk_left", "walk_right"):
                self.mood = "idle"
                self.frame_idx = 0
            self._save_config()

        # Perform roaming step
        if self.roam_dir != 0 and not self.dragging:
            canvas_w, canvas_h, _, _ = self._canvas_size()
            sw = self.root.winfo_screenwidth()
            nx = self.root.winfo_x() + self.roam_dir * 4
            ny = self.root.winfo_y()
            if nx <= 12:
                self.roam_dir = 1
                self.mood = "walk_right"
            elif nx >= sw - canvas_w - 12:
                self.roam_dir = -1
                self.mood = "walk_left"
            else:
                self.root.geometry(f"+{nx}+{ny}")

        # Auto-sleep after idle timeout
        if (
            self.auto_sleep
            and not self.external_lock
            and self.mood == "idle"
            and (now - self.last_interaction) > IDLE_SLEEP_SEC
        ):
            self.mood = "sleepy"
            self.frame_idx = 0

        # Ambient particles for sleepy mood
        if self.mood == "sleepy" and random.random() < 0.16:
            self._spawn_particles("zzz", count=1)

        # Occasional cheerful chirp or short stroll while idle
        if (
            not self.external_lock
            and not self.dragging
            and self.mood == "idle"
            and not self.bubble_text
            and (now - self.last_chirp) > IDLE_CHIRP_SEC
        ):
            self.last_chirp = now
            if self.roam_enabled and random.random() < 0.45:
                self.roam_dir = random.choice([-1, 1])
                self.roam_until = now + random.uniform(3.5, 6.0)
                self.mood = "walk_right" if self.roam_dir > 0 else "walk_left"
                self.frame_idx = 0
            else:
                self.set_mood(
                    random.choice(["wave", "happy", "idle"]),
                    message=random.choice(IDLE_CHIRPS),
                    duration=3.5,
                    source="chirp",
                )

        # Expire bubble
        if self.bubble_text and now >= self.bubble_until:
            self.bubble_text = ""
            self._render_bubble()

        self._draw_current_frame()
        frames = self.tk_sprites.get(self.mood) or self.tk_sprites["idle"]
        self.frame_idx = (self.frame_idx + 1) % len(frames)

        delay = FRAME_DELAY_MS.get(self.mood, 300)
        self.root.after(delay, self._animate)

    def _tick_timers(self):
        now = time.time()

        # Check Pomodoro completion
        if self.pomodoro_end > 0 and now >= self.pomodoro_end:
            kind = self.pomodoro_kind
            mins = self.pomodoro_minutes
            self.pomodoro_end = 0.0
            self.pomodoro_kind = ""
            play_sfx("pomodoro", self.sound_enabled)
            self._spawn_particles("confetti", count=12)
            if kind == "focus":
                self.stats["focus_minutes_today"] = int(self.stats.get("focus_minutes_today", 0)) + mins
                self.set_mood("celebrate", message=f"Xong {mins}p tập trung! Nghỉ xíu nhé~ 🎉", duration=8.0, source="pomodoro_done")
                self._add_xp(25, "pomodoro")
            else:
                self.set_mood("wave", message="Hết giờ nghỉ rồi, chiến tiếp nào! 💪", duration=6.0, source="pomodoro_done")

        # Check 20-20-20 eye-break reminder
        if self.eye_break_enabled and (now - self.last_eye_break) > EYE_BREAK_SEC:
            self.last_eye_break = now
            if self.mood in ("idle", "coding"):
                play_sfx("pet", self.sound_enabled)
                self.show_bubble("Nhìn xa 20s cho đỡ mỏi mắt nhé~ 👀", duration=6.0)

        self.root.after(1000, self._tick_timers)

    # ------------------------------------------------------------------
    # External Antigravity Sync (HTTP + JSON fallback, deduplicated)
    # ------------------------------------------------------------------
    def _apply_external_payload(self, data: dict):
        if not isinstance(data, dict):
            return
        seq = int(data.get("seq", 0) or 0)
        if seq and seq <= self.last_seq:
            return
        if seq:
            self.last_seq = seq

        self._roll_daily_stats_and_streak()
        mood = str(data.get("mood", "")).strip().lower()
        message = str(data.get("message", "")).strip()
        duration = float(data.get("duration", 0) or 0)
        event_type = str(data.get("event_type", "")).strip().lower()

        if event_type == "task_done":
            self.stats["tasks_done_today"] = int(self.stats.get("tasks_done_today", 0)) + 1
            play_sfx("task_done", self.sound_enabled)
            self._spawn_particles("confetti", count=10)
            mood = "celebrate"
            self._add_xp(15, "task_done")
        elif event_type == "error":
            self.stats["errors_today"] = int(self.stats.get("errors_today", 0)) + 1
            play_sfx("error", self.sound_enabled)
            self._save_info()
        elif event_type == "needs_input":
            play_sfx("needs_input", self.sound_enabled)
            self._spawn_particles("heart", count=2)

        self.roam_dir = 0
        if mood and mood in self.tk_sprites:
            self.set_mood(mood, message=message, duration=duration, source="external")
        elif message:
            self.show_bubble(message, duration=max(duration, 4.0))

    def _poll_external(self):
        with self._lock:
            payload = self._pending_external
            self._pending_external = None
        if payload is not None:
            self._apply_external_payload(payload)

        try:
            if os.path.exists(STATE_FILE):
                mtime = os.path.getmtime(STATE_FILE)
                if mtime > self.last_state_mtime:
                    self.last_state_mtime = mtime
                    with open(STATE_FILE, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    self._apply_external_payload(data)
        except Exception:
            pass

        self.root.after(260, self._poll_external)

    def _start_http_server(self):
        app = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, format, *args):
                pass

            def _send_json(self, code, payload):
                raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def do_GET(self):
                if self.path == "/status":
                    self._send_json(200, {
                        "ok": True,
                        "mood": app.mood,
                        "level": app.stats.get("level", 1),
                        "xp": app.stats.get("xp", 0),
                        "streak_days": app.stats.get("streak_days", 1),
                        "pet_count": app.stats.get("pet_count", 0),
                        "feed_count": app.stats.get("feed_count", 0),
                        "tasks_done_today": app.stats.get("tasks_done_today", 0),
                        "errors_today": app.stats.get("errors_today", 0),
                        "moods": list(app.tk_sprites.keys()),
                    })
                else:
                    self._send_json(404, {"ok": False, "error": "not found"})

            def do_POST(self):
                if self.path == "/state":
                    try:
                        length = int(self.headers.get("Content-Length", "0"))
                        body = self.rfile.read(length).decode("utf-8")
                        data = json.loads(body) if body else {}
                        with app._lock:
                            app._pending_external = data
                        self._send_json(200, {"ok": True, "received": data})
                    except Exception as exc:
                        self._send_json(400, {"ok": False, "error": str(exc)})
                else:
                    self._send_json(404, {"ok": False, "error": "not found"})

        def run():
            try:
                server = http.server.ThreadingHTTPServer(("127.0.0.1", HTTP_PORT), Handler)
                server.serve_forever()
            except OSError:
                pass

        threading.Thread(target=run, daemon=True).start()


def enable_windows_dpi():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass


def main():
    enable_windows_dpi()
    if not ensure_single_instance():
        return
    root = tk.Tk()
    PandaPetApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
