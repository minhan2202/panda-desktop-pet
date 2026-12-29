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
    SKINS,
    TRANSPARENT_HEX,
    build_sprites,
    flatten_for_tk,
)

SKIN_LABELS = {
    "panda": "🐼 Gấu trúc & Tre",
    "sloth": "🦥 Lười Đôi Chill",
}

SLOTH_PET_MESSAGES = [
    "Từ từ thôiii… sướng quá~ 🦥",
    "Hai đứa tui thích lắm nè!",
    "Chill thôi bạn ơi, không vội~",
    "Xoa nữa đi, đang loading… 3%",
    "Hôm nay code chậm mà chắc nhé!",
    "Ngáp cái rồi canh màn hình tiếp~",
]

SLOTH_FEED_MESSAGES = [
    "Cà phê sữa đá hết sẩy! ☕",
    "Ngụm này tỉnh cả hai đứa~",
    "Bé con thích lá xanh lắm! 🌿",
    "Uống xong lại muốn ngủ… zZ",
]

SLOTH_IDLE_CHIRPS = [
    "Uống miếng nước chill chill~ 💧",
    "Nghỉ xíu đi, deadline còn xa~",
    "Từ từ rồi bug cũng tự sợ thôi!",
    "Hai đứa tui đang ôm cành cây nè 🌿",
    "Tâm bất biến giữa dòng bug vạn biến…",
]

DIZZY_MESSAGES = [
    "Á á chóng mặt quáaa~ 😵",
    "Dừng lại đi tui say xe rồi!",
    "Thấy 2 ông mặt trời luôn! ✦",
    "Đầu quay như chong chóng~",
]

LAND_MESSAGES = [
    "Hạ cánh an toàn! 🪂",
    "Ui nảy tưng tưng luôn~",
    "Bịch! Đau mông xíu thôi!",
    "Parkour đỉnh cao! 😎",
]

THROW_MESSAGES = [
    "Weeeee~ bay rồi! 🚀",
    "Éc! Ném xiên chuẩn vật lý!",
    "Cho tui xin cái dù đi! 🪂",
    "Tốc độ ánh sáng đâyyy~",
]

WALL_MESSAGES = [
    "Đập tường luôn rồi! 💥",
    "Bốp! Cứng quá trời!",
    "Bật lại nào! 🏓",
]

FORTUNES = [
    "Quẻ đại cát: Hôm nay merge không conflict! 🎉",
    "Cẩn thận dấu ; trốn đâu đó lúc 17h! 👀",
    "Bug này sẽ tự biến mất sau 1 ly cà phê ☕",
    "Trà sữa full topping đang vẫy gọi bạn~ 🧋",
    "Hôm nay code chạy 1 phát ăn ngay! ✨",
    "Đừng deploy thứ 6 lúc 17h59 nha sếp! 😅",
    "Ai đó sắp khen code của bạn xịn đó! 💖",
    "Thở sâu 3 giây rồi fix tiếp là ra liền! 🌿",
    "May mắn: hôm nay không gặp bug vô lý! 🍀",
    "Lương tinh thần +999 nhờ bé pet dễ thương!",
]

PLAYDATE_LINES = [
    ("Gấu trúc ơi cho miếng tre đi~", "Oke nè, cho mượn 1 cọng! 🎋"),
    ("Hôm nay chill không bạn?", "Chill hết nấc luôn! ☕"),
    ("Code xong chưa zị?", "Gần xong rồi, cố lên! 💪"),
    ("Đổi chỗ ngồi xíu nha~", "Bám chắc cành cây nhé! 🌿"),
]

ACCESSORIES = {
    "none": ("Không đeo", 1),
    "crown": ("👑 Vương miện (Lv.10)", 10),
    "sunglasses": ("😎 Kính râm (Lv.5)", 5),
    "headphones": ("🎧 Tai nghe (Lv.20)", 20),
}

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
        self.skin = str(self.config.get("skin", "panda"))
        if self.skin not in SKINS:
            self.skin = "panda"
        self.scale = float(self.config.get("scale", 1.0))
        self.always_on_top = bool(self.config.get("always_on_top", True))
        self.show_bubbles = bool(self.config.get("show_bubbles", True))
        self.auto_sleep = bool(self.config.get("auto_sleep", True))
        self.sound_enabled = bool(self.config.get("sound_enabled", True))
        self.roam_enabled = bool(self.config.get("roam_enabled", True))
        self.patrol_mode = bool(self.config.get("patrol_mode", False))
        self.eye_break_enabled = bool(self.config.get("eye_break_enabled", False))
        self.gravity_enabled = bool(self.config.get("gravity_enabled", True))
        self.accessory = str(self.config.get("accessory", "none"))
        if self.accessory not in ACCESSORIES:
            self.accessory = "none"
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

        # Roaming, physics & combo state
        self.roam_dir = 0  # -1 left, +1 right, 0 stopped
        self.roam_until = 0.0
        self.fall_vy = 0.0
        self.is_falling = False
        self.task_combo = 0
        self.last_night_warn = 0.0
        self.drag_samples = []  # recent (t, x_root) for shake-to-dizzy
        self.throw_samples = []  # recent (t, x_root, y_root) for 2D throw velocity
        self.fall_vx = 0.0
        self.phys_x = 0.0
        self.phys_y = 0.0
        self.last_phys_t = 0.0
        self.throw_bounces = 0

        # Companion playdate window
        self.buddy_win = None
        self.buddy_canvas = None
        self.buddy_sprites = None
        self.buddy_frame_idx = 0
        self.buddy_sprite_item = None
        self.buddy_after_id = None
        self.last_playdate_chat = 0.0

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
        self.raw_sprites = build_sprites(self.skin)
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
        self.accessory_items = []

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
        self._step_roam()
        self._poll_external()
        self._tick_timers()

    # ------------------------------------------------------------------
    # Persistence (config.json & pet_info.json)
    # ------------------------------------------------------------------
    def _load_config(self) -> dict:
        defaults = {
            "skin": "panda",
            "scale": 1.0,
            "always_on_top": True,
            "show_bubbles": True,
            "auto_sleep": True,
            "sound_enabled": True,
            "roam_enabled": True,
            "patrol_mode": False,
            "eye_break_enabled": False,
            "gravity_enabled": True,
            "accessory": "none",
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
                "skin": self.skin,
                "scale": self.scale,
                "always_on_top": self.always_on_top,
                "show_bubbles": self.show_bubbles,
                "auto_sleep": self.auto_sleep,
                "sound_enabled": self.sound_enabled,
                "roam_enabled": self.roam_enabled,
                "patrol_mode": self.patrol_mode,
                "eye_break_enabled": self.eye_break_enabled,
                "gravity_enabled": self.gravity_enabled,
                "accessory": self.accessory,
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

    def _virtual_bounds(self):
        """Return (left, top, right, bottom) spanning ALL connected monitors on Windows."""
        try:
            u = ctypes.windll.user32
            left = int(u.GetSystemMetrics(76))    # SM_XVIRTUALSCREEN
            top = int(u.GetSystemMetrics(77))     # SM_YVIRTUALSCREEN
            width = int(u.GetSystemMetrics(78))   # SM_CXVIRTUALSCREEN
            height = int(u.GetSystemMetrics(79))  # SM_CYVIRTUALSCREEN
            if width > 0 and height > 0:
                return left, top, left + width, top + height
        except Exception:
            pass
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        return 0, 0, sw, sh

    def _clamp_pos(self, x, y, w, h):
        v_left, v_top, v_right, v_bottom = self._virtual_bounds()
        x = max(v_left, min(int(x), max(v_left, v_right - w)))
        y = max(v_top, min(int(y), max(v_top, v_bottom - h)))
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
        self.menu.add_command(label="🔮 Xin quẻ dev hôm nay", command=self._draw_fortune)
        self.menu.add_command(label="📝 Ghi chú / Đổi câu nói", command=self._quick_note)
        self.menu.add_command(label="Cho ăn tre/cà phê 🎋☕ (+10 XP)", command=self._feed)
        self.menu.add_separator()

        skin_menu = tk.Menu(self.menu, tearoff=0)
        for sk, label in SKIN_LABELS.items():
            skin_menu.add_command(label=label, command=lambda s=sk: self._set_skin(s))
        self.menu.add_cascade(label="🎭 Đổi skin", menu=skin_menu)

        acc_menu = tk.Menu(self.menu, tearoff=0)
        for key, (label, _req) in ACCESSORIES.items():
            acc_menu.add_command(label=label, command=lambda a=key: self._set_accessory(a))
        self.menu.add_cascade(label="👑 Phụ kiện (theo Level)", menu=acc_menu)

        self.buddy_var = tk.BooleanVar(value=False)
        self.menu.add_checkbutton(label="👯 Gọi thêm bạn (Playdate)", variable=self.buddy_var, command=self._toggle_buddy)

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

        self.patrol_var = tk.BooleanVar(value=self.patrol_mode)
        self.menu.add_checkbutton(label="🏃 Chạy qua chạy lại (Trái ⇄ Phải)", variable=self.patrol_var, command=self._toggle_patrol)

        self.gravity_var = tk.BooleanVar(value=self.gravity_enabled)
        self.menu.add_checkbutton(label="Vật lý rơi nảy (Gravity)", variable=self.gravity_var, command=self._toggle_gravity)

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
        now = time.time()
        self.dragging = True
        self.moved_during_drag = False
        self.is_falling = False
        self.fall_vx = 0.0
        self.fall_vy = 0.0
        self.roam_dir = 0
        self.drag_samples = [(now, event.x_root)]
        self.throw_samples = [(now, event.x_root, event.y_root)]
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

        # Track recent 2D positions for true projectile throw velocity
        now = time.time()
        self.throw_samples.append((now, event.x_root, event.y_root))
        self.throw_samples = [(t, x, y) for (t, x, y) in self.throw_samples if (now - t) <= 0.16]

        # Track rapid horizontal reversals for Shake-to-Dizzy!
        self.drag_samples.append((now, event.x_root))
        self.drag_samples = [(t, x) for (t, x) in self.drag_samples if (now - t) <= 0.7]
        if len(self.drag_samples) >= 8:
            reversals = 0
            last_dir = 0
            for i in range(1, len(self.drag_samples)):
                step = self.drag_samples[i][1] - self.drag_samples[i - 1][1]
                if abs(step) < 6:
                    continue
                cur_dir = 1 if step > 0 else -1
                if last_dir and cur_dir != last_dir:
                    reversals += 1
                last_dir = cur_dir
            if reversals >= 4:
                self.drag_samples.clear()
                play_sfx("error", self.sound_enabled)
                self._spawn_particles("confetti", count=6)
                self.set_mood("alert", message=random.choice(DIZZY_MESSAGES), duration=3.0, source="dizzy")

    def _compute_throw_velocity(self):
        """Estimate launch (vx, vy) in px/s from recent drag gesture samples."""
        if len(self.throw_samples) < 2:
            return 0.0, 0.0
        t0, x0, y0 = self.throw_samples[0]
        t1, x1, y1 = self.throw_samples[-1]
        dt = t1 - t0
        if dt < 0.015:
            return 0.0, 0.0
        # If user held still before releasing, launch velocity should be near 0
        if (time.time() - t1) > 0.12:
            return 0.0, 0.0
        vx = (x1 - x0) / dt
        vy = (y1 - y0) / dt
        # Clamp to fun playable bounds
        max_v = 2400.0
        vx = max(-max_v, min(max_v, vx))
        vy = max(-max_v, min(max_v, vy))
        return vx, vy

    def _on_release(self, _event):
        was_click = self.dragging and not self.moved_during_drag
        was_drag = self.dragging and self.moved_during_drag
        self.dragging = False
        if was_drag:
            vx, vy = self._compute_throw_velocity()
            self.throw_samples.clear()
            self._save_config()
            if self.gravity_enabled:
                self._start_throw(vx, vy)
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
    # Interactions & Actions (2D Projectile Physics!)
    # ------------------------------------------------------------------
    def _floor_y(self) -> int:
        _, canvas_h, _, _ = self._canvas_size()
        _, _, _, v_bottom = self._virtual_bounds()
        return max(0, v_bottom - canvas_h - 56)

    def _start_throw(self, vx: float, vy: float):
        floor_y = self._floor_y()
        cur_x = float(self.root.winfo_x())
        cur_y = float(self.root.winfo_y())
        speed = (vx * vx + vy * vy) ** 0.5

        # Start physics if airborne OR launched with real horizontal/upward speed
        if cur_y < floor_y - 12 or abs(vx) > 140 or vy < -140:
            self.is_falling = True
            self.phys_x = cur_x
            self.phys_y = cur_y
            self.fall_vx = vx
            self.fall_vy = vy
            self.last_phys_t = time.time()
            self.throw_bounces = 0
            if speed > 480:
                play_sfx("pet", self.sound_enabled)
                self._spawn_particles("confetti", count=5)
                if vx > 150:
                    self.mood = "walk_right"
                elif vx < -150:
                    self.mood = "walk_left"
                self.show_bubble(random.choice(THROW_MESSAGES), duration=2.2)
            self._step_physics()

    def _step_physics(self):
        """Real dt-integrated 2D projectile motion with gravity, drag, wall & floor bounce."""
        if not self.is_falling or self.dragging:
            self.is_falling = False
            return

        now = time.time()
        dt = now - self.last_phys_t
        self.last_phys_t = now
        dt = max(0.004, min(0.05, dt))

        v_left, v_top, v_right, _ = self._virtual_bounds()
        canvas_w, _, _, _ = self._canvas_size()
        min_x = float(v_left)
        max_x = float(max(v_left, v_right - canvas_w))
        min_y = float(v_top)
        floor_y = float(self._floor_y())

        # Kinematics: gravity acceleration + gentle air resistance
        gravity = 2400.0  # px/s^2
        air_drag = 0.994 ** (dt * 60.0)
        self.fall_vy += gravity * dt
        self.fall_vx *= air_drag

        self.phys_x += self.fall_vx * dt
        self.phys_y += self.fall_vy * dt

        hit_wall = False
        # Left / right wall bounce across ALL monitors
        if self.phys_x < min_x:
            self.phys_x = min_x
            if abs(self.fall_vx) > 380:
                hit_wall = True
            self.fall_vx = abs(self.fall_vx) * 0.66
            self.mood = "walk_right"
        elif self.phys_x > max_x:
            self.phys_x = max_x
            if abs(self.fall_vx) > 380:
                hit_wall = True
            self.fall_vx = -abs(self.fall_vx) * 0.66
            self.mood = "walk_left"

        # Ceiling bounce
        if self.phys_y < min_y:
            self.phys_y = min_y
            self.fall_vy = abs(self.fall_vy) * 0.55

        if hit_wall:
            play_sfx("error", self.sound_enabled)
            self._spawn_particles("bamboo", count=5)
            self.show_bubble(random.choice(WALL_MESSAGES), duration=1.8)

        # Floor bounce + ground friction
        grounded_stop = False
        if self.phys_y >= floor_y:
            self.phys_y = floor_y
            if self.fall_vy > 190:
                # Elastic bounce with slight energy loss & horizontal friction
                self.fall_vy = -self.fall_vy * 0.54
                self.fall_vx *= 0.84
                self.throw_bounces += 1
                self._spawn_particles("bamboo", count=3)
            else:
                # Sliding/rolling on the floor with kinetic friction
                self.fall_vy = 0.0
                self.fall_vx *= 0.88 ** (dt * 60.0)
                if abs(self.fall_vx) < 28.0:
                    grounded_stop = True

        self.root.geometry(f"+{int(round(self.phys_x))}+{int(round(self.phys_y))}")

        if grounded_stop:
            self.is_falling = False
            self.fall_vx = 0.0
            self.fall_vy = 0.0
            self._save_config()
            if self.throw_bounces > 0:
                self._spawn_particles("bamboo", count=4)
                self.show_bubble(random.choice(LAND_MESSAGES), duration=2.4)
            return

        self.root.after(16, self._step_physics)

    def _draw_fortune(self):
        play_sfx("task_done", self.sound_enabled)
        self._spawn_particles("confetti", count=10)
        self.set_mood("celebrate", message=random.choice(FORTUNES), duration=5.5, source="fortune")

    def _set_accessory(self, acc_key: str):
        if acc_key not in ACCESSORIES:
            return
        label, req_lvl = ACCESSORIES[acc_key]
        cur_lvl = int(self.stats.get("level", 1))
        if cur_lvl < req_lvl:
            play_sfx("error", self.sound_enabled)
            self.show_bubble(f"Cần đạt Lv.{req_lvl} để mở {label}! 🔒", duration=3.5)
            return
        self.accessory = acc_key
        self._draw_accessory()
        self._save_config()
        if acc_key != "none":
            play_sfx("pet", self.sound_enabled)
            self._spawn_particles("confetti", count=6)
            self.show_bubble(f"Ngầu đét với {label}! ✨", duration=3.0)

    def _clear_accessory_items(self):
        for item in self.accessory_items:
            self.canvas.delete(item)
        self.accessory_items = []

    def _draw_accessory(self):
        self._clear_accessory_items()
        if self.accessory == "none":
            return
        canvas_w, _, _, sprite_h = self._canvas_size()
        cx = canvas_w // 2
        top_y = BUBBLE_AREA_H + int(sprite_h * 0.14)
        eye_y = BUBBLE_AREA_H + int(sprite_h * 0.43)

        if self.accessory == "crown":
            pts = [
                cx - 18, top_y + 10,
                cx - 20, top_y - 6,
                cx - 9, top_y + 2,
                cx, top_y - 10,
                cx + 9, top_y + 2,
                cx + 20, top_y - 6,
                cx + 18, top_y + 10,
            ]
            c = self.canvas.create_polygon(pts, fill="#ffd452", outline="#5c4312", width=2)
            gem = self.canvas.create_oval(cx - 3, top_y + 2, cx + 3, top_y + 8, fill="#ff5b77", outline="")
            self.accessory_items.extend([c, gem])
        elif self.accessory == "sunglasses":
            g1 = self.canvas.create_rectangle(cx - 22, eye_y - 5, cx - 4, eye_y + 7, fill="#1f1b24", outline="#111111", width=2)
            g2 = self.canvas.create_rectangle(cx + 4, eye_y - 5, cx + 22, eye_y + 7, fill="#1f1b24", outline="#111111", width=2)
            br = self.canvas.create_line(cx - 4, eye_y, cx + 4, eye_y, fill="#111111", width=2)
            hl = self.canvas.create_line(cx - 19, eye_y - 2, cx - 14, eye_y - 2, fill="#ffffff", width=2)
            self.accessory_items.extend([g1, g2, br, hl])
        elif self.accessory == "headphones":
            arc = self.canvas.create_arc(cx - 36, top_y + 2, cx + 36, top_y + 62, start=0, extent=180, style="arc", outline="#ff6b8b", width=5)
            l_cup = self.canvas.create_oval(cx - 42, eye_y - 10, cx - 28, eye_y + 12, fill="#ff6b8b", outline="#2e2422", width=2)
            r_cup = self.canvas.create_oval(cx + 28, eye_y - 10, cx + 42, eye_y + 12, fill="#ff6b8b", outline="#2e2422", width=2)
            self.accessory_items.extend([arc, l_cup, r_cup])

    def _toggle_gravity(self):
        self.gravity_enabled = bool(self.gravity_var.get())
        self._save_config()

    def _toggle_buddy(self):
        if self.buddy_var.get():
            self._open_buddy()
        else:
            self._close_buddy()

    def _open_buddy(self):
        self._close_buddy()
        buddy_skin = "panda" if self.skin == "sloth" else "sloth"
        raw = build_sprites(buddy_skin)
        self.buddy_sprites = [
            ImageTk.PhotoImage(flatten_for_tk(f, scale=max(0.7, self.scale * 0.85)))
            for f in raw["idle"]
        ]
        self.buddy_frame_idx = 0

        win = tk.Toplevel(self.root)
        self.buddy_win = win
        win.overrideredirect(True)
        win.attributes("-topmost", self.always_on_top)
        win.configure(bg=TRANSPARENT_HEX)
        try:
            win.attributes("-transparentcolor", TRANSPARENT_HEX)
        except tk.TclError:
            pass
        bw = 160
        bh = 160
        bx = max(6, self.root.winfo_x() - bw + 20)
        by = self.root.winfo_y() + (self._canvas_size()[1] - bh)
        win.geometry(f"{bw}x{bh}+{bx}+{by}")

        c = tk.Canvas(win, width=bw, height=bh, bg=TRANSPARENT_HEX, highlightthickness=0, bd=0)
        c.pack()
        self.buddy_canvas = c
        self.buddy_sprite_item = c.create_image(bw // 2, bh // 2, image=self.buddy_sprites[0])
        self._animate_buddy()
        self.last_playdate_chat = time.time() - 12
        self.show_bubble("Có bạn qua chơi nè! 👯", duration=3.0)

    def _animate_buddy(self):
        if self.buddy_win is None or not self.buddy_win.winfo_exists():
            return
        img = self.buddy_sprites[self.buddy_frame_idx % len(self.buddy_sprites)]
        self.buddy_canvas.itemconfig(self.buddy_sprite_item, image=img)
        self.buddy_frame_idx = (self.buddy_frame_idx + 1) % len(self.buddy_sprites)

        # Follow smoothly beside main pet
        bw = 160
        bh = 160
        target_x = self.root.winfo_x() - bw + 26
        if target_x < 6:
            target_x = self.root.winfo_x() + self._canvas_size()[0] - 26
        target_y = self.root.winfo_y() + (self._canvas_size()[1] - bh)
        self.buddy_win.geometry(f"+{target_x}+{target_y}")

        # Occasional playful chat line
        if (time.time() - self.last_playdate_chat) > 28 and not self.bubble_text:
            self.last_playdate_chat = time.time()
            line_a, line_b = random.choice(PLAYDATE_LINES)
            self.show_bubble(f"{line_a}\n→ {line_b}", duration=4.5)

        self.buddy_after_id = self.root.after(260, self._animate_buddy)

    def _close_buddy(self):
        if self.buddy_after_id is not None:
            try:
                self.root.after_cancel(self.buddy_after_id)
            except Exception:
                pass
            self.buddy_after_id = None
        if self.buddy_win is not None:
            try:
                self.buddy_win.destroy()
            except Exception:
                pass
            self.buddy_win = None

    def _set_skin(self, new_skin: str):
        if new_skin not in SKINS or new_skin == self.skin:
            return
        self.skin = new_skin
        self.raw_sprites = build_sprites(self.skin)
        self._rebuild_tk_sprites()
        self._draw_current_frame()
        self._save_config()
        if self.buddy_win is not None and self.buddy_win.winfo_exists():
            self._open_buddy()
        play_sfx("pet", self.sound_enabled)
        self._spawn_particles("confetti", count=8)
        msg = "Chào bạn, tụi mình chill thôi~ 🦥☕" if self.skin == "sloth" else "Gấu trúc quay lại rồi nè! 🐼🎋"
        self.set_mood("wave", message=msg, duration=3.5, source="skin")

    def _pet(self):
        self.stats["pet_count"] = int(self.stats.get("pet_count", 0)) + 1
        self.last_interaction = time.time()
        self.last_chirp = time.time()
        self.roam_dir = 0
        play_sfx("pet", self.sound_enabled)
        self._spawn_particles("heart", count=4)
        pc = self.stats["pet_count"]
        pool = SLOTH_PET_MESSAGES if self.skin == "sloth" else PET_MESSAGES
        if pc % 5 == 0:
            msg = f"Được xoa {pc} lần rồi, sướng xỉu! 🥰"
        else:
            msg = random.choice(pool)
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
        pool = SLOTH_FEED_MESSAGES if self.skin == "sloth" else FEED_MESSAGES
        if fc % 3 == 0:
            if self.skin == "sloth":
                msg = f"Uống hết {fc} ly cà phê rồi~ ☕"
            else:
                msg = f"No căng bụng với {fc} cọng tre! 🎋"
        else:
            msg = random.choice(pool)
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
        v_left, _, v_right, _ = self._virtual_bounds()
        x = self.root.winfo_x()
        y = self.root.winfo_y()
        target_x = (v_left + 6) if (x + canvas_w // 2) < ((v_left + v_right) // 2) else (v_right - canvas_w - 6)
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
        if not self.roam_enabled and not self.patrol_mode:
            self.roam_dir = 0
        self._save_config()

    def _toggle_patrol(self):
        self.patrol_mode = bool(self.patrol_var.get())
        if self.patrol_mode:
            self.roam_dir = 1
            self.roam_until = 0.0
            self.mood = "walk_right"
            self.frame_idx = 0
            self.show_bubble("Chạy tuần tra trái ⇄ phải đây! 🏃💨", duration=3.0)
        else:
            self.roam_dir = 0
            if self.mood in ("walk_left", "walk_right"):
                self.mood = "idle"
                self.frame_idx = 0
            self.show_bubble("Nghỉ chân đứng yên nha~", duration=2.5)
        self._save_config()

    def _step_roam(self):
        now = time.time()
        should_walk = (
            not self.dragging
            and not self.is_falling
            and (
                (self.patrol_mode and self.mood in ("idle", "walk_left", "walk_right"))
                or (self.roam_dir != 0 and now < self.roam_until and self.mood in ("walk_left", "walk_right"))
            )
        )
        if should_walk:
            if self.roam_dir == 0:
                self.roam_dir = 1
            canvas_w, _, _, _ = self._canvas_size()
            v_left, _, v_right, _ = self._virtual_bounds()
            nx = self.root.winfo_x() + self.roam_dir * 4
            ny = self.root.winfo_y()
            if nx <= v_left + 6:
                nx = v_left + 6
                self.roam_dir = 1
                self.mood = "walk_right"
            elif nx >= v_right - canvas_w - 6:
                nx = max(v_left + 6, v_right - canvas_w - 6)
                self.roam_dir = -1
                self.mood = "walk_left"
            else:
                self.mood = "walk_right" if self.roam_dir > 0 else "walk_left"
            self.root.geometry(f"+{nx}+{ny}")
        elif self.roam_dir != 0 and not self.patrol_mode and now >= self.roam_until:
            self.roam_dir = 0
            if self.mood in ("walk_left", "walk_right"):
                self.mood = "idle"
                self.frame_idx = 0
            self._save_config()

        self.root.after(30, self._step_roam)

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

        title_text = f"🦥 Lười Đôi Chill — Lv.{lvl}" if self.skin == "sloth" else f"🐼 Panda Bamboo — Lv.{lvl}"
        tk.Label(
            win,
            text=title_text,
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
        self._close_buddy()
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
        self._draw_accessory()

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

        # Stop roaming when timer expires (handled smoothly by _step_roam)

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

        # Occasional cheerful chirp or full-screen stroll while idle
        if (
            not self.external_lock
            and not self.dragging
            and not self.patrol_mode
            and self.mood == "idle"
            and not self.bubble_text
            and (now - self.last_chirp) > 16
        ):
            self.last_chirp = now
            if self.roam_enabled and random.random() < 0.65:
                self.roam_dir = random.choice([-1, 1])
                self.roam_until = now + random.uniform(12.0, 22.0)
                self.mood = "walk_right" if self.roam_dir > 0 else "walk_left"
                self.frame_idx = 0
            else:
                chirps = SLOTH_IDLE_CHIRPS if self.skin == "sloth" else IDLE_CHIRPS
                self.set_mood(
                    random.choice(["wave", "happy", "idle"]),
                    message=random.choice(chirps),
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

        # Gentle late-night reminder (23:00 - 05:00, once per hour)
        hr = datetime.datetime.now().hour
        if (hr >= 23 or hr < 5) and (now - self.last_night_warn) > 3600:
            self.last_night_warn = now
            self.show_bubble("Khuya rồi ngủ sớm đi sếp ơi~ 🌙", duration=6.5)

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
        new_skin = str(data.get("skin", "")).strip().lower()
        if new_skin in SKINS and new_skin != self.skin:
            self._set_skin(new_skin)
        mood = str(data.get("mood", "")).strip().lower()
        message = str(data.get("message", "")).strip()
        duration = float(data.get("duration", 0) or 0)
        event_type = str(data.get("event_type", "")).strip().lower()

        if event_type == "task_done":
            self.task_combo += 1
            self.stats["tasks_done_today"] = int(self.stats.get("tasks_done_today", 0)) + 1
            play_sfx("task_done", self.sound_enabled)
            self._spawn_particles("confetti", count=10)
            mood = "celebrate"
            if self.task_combo in (3, 5, 10) or (self.task_combo > 10 and self.task_combo % 5 == 0):
                self._spawn_particles("confetti", count=16)
                message = f"Winstreak x{self.task_combo}! Đỉnh nóc kịch trần! 🔥"
            self._add_xp(15, "task_done")
        elif event_type == "error":
            self.task_combo = 0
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
