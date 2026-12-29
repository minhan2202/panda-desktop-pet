# Panda & Sloth Desktop Pet 🐼🦥🎋

Desktop pet pixel-art siêu nhẹ cho Windows, **đồng bộ trạng thái thời gian thực với Antigravity** (suy nghĩ, sửa file, chạy lệnh, gặp lỗi, ăn mừng khi xong việc) — kèm **2 skin có sẵn: Gấu trúc & Tre 🐼** và **Lười Đôi Chill 🦥**!

![Panda Preview](sprites_hq/_preview_light.png)
![Sloth Preview](skins/sloth/_preview_light.png)

## ✨ Tính năng nổi bật

- **Cập nhật theo thời gian thực với Antigravity** qua Lifecycle Hooks (`hooks.json`):
  - Hiện **đúng ngữ cảnh đang làm** (tên file đang sửa/đọc, tóm tắt lệnh đang chạy, từ khóa tìm kiếm).
  - Tự đổi tư thế: `thinking`, `coding` (gõ laptop mini logo lá tre), `alert` (khi lỗi hoặc chờ bạn trả lời), `celebrate` (ăn mừng + confetti khi xong task).
  - **Winstreak Combo:** hoàn thành liên tiếp `3 / 5 / 10` task không lỗi sẽ bắn pháo hoa ăn mừng!
- **2 skin pixel-art đổi nóng ngay trong menu:**
  - `🐼 Gấu trúc & Tre` (`sprites_hq/`)
  - `🦥 Lười Đôi Chill` (`skins/sloth/`) — kèm bộ lời thoại chill riêng!
- **Vật lý ném xiên 2D thật sự (60 FPS):**
  - Vẩy chuột ném bé theo đường **parabol thật** (vận tốc `(vx, vy)`, trọng lực `g = 2400 px/s²`, lực cản không khí, bật tường, bật trần, bật sàn & ma sát trượt!).
  - **Lắc mạnh (Shake-to-Dizzy)** để bé quay mòng mòng bung confetti.
- **Hỗ trợ đa màn hình (2+ monitors):**
  - Menu **`🏃 Chạy qua chạy lại (Trái ⇄ Phải)`** đi mượt xuyên suốt tất cả các màn hình nối liền nhau (đọc vùng ảo bằng `GetSystemMetrics`).
- **Tương tác vui vẻ khác:**
  - **Kéo thả** đặt ở bất kỳ đâu, tự nhớ vị trí & cài đặt (`config.json`).
  - **Click trái** xoa đầu (nảy tim `♥` + `+5 XP`), **Double-click** cho ăn tre/cà phê sữa đá (`+10 XP`).
  - **Click phải** mở menu:
    - 🎭 Đổi skin (`Gấu trúc 🐼` / `Lười Đôi 🦥`)
    - 👯 **Gọi thêm bạn (Playdate)** — rủ cả 2 bé cùng ngồi chơi & tán gẫu!
    - 👑 **Phụ kiện mở khóa theo Level:** Kính râm (`Lv.5`), Vương miện (`Lv.10`), Tai nghe gaming (`Lv.20`)
    - 🔮 **Xin quẻ dev hôm nay**
    - 📊 Thống kê & Cấp độ (XP, Level, Streak ngày, số task xong/lỗi hôm nay)
    - 📝 Ghi chú nhanh, 🍅 Pomodoro 25/5 & Nhắc nghỉ mắt `20-20-20`
    - 📏 Kích thước (`120 / 160 / 200px`), độ mờ (`100 / 85 / 70%`), gắn mép màn hình (Peek Mode)
    - 🔊 Âm thanh dễ thương tùy chọn (`winsound`), nhắc ngủ sau `23h00`, tự đi dạo, tự ngủ, khởi động cùng Windows.
- **Siêu nhẹ, dễ chỉnh sửa:** Chỉ cần **Python 3.9+** và **Pillow** (không cần PyQt/Electron).

---

## 🚀 Cài đặt nhanh (Windows)

### Bước 1: Tải mã nguồn
```powershell
git clone https://github.com/minhan2202/panda-desktop-pet.git
cd panda-desktop-pet
```

### Bước 2: Chạy cài đặt 1-click
Bấm đúp vào **`setup.bat`** — script sẽ tự động:
1. Cài `Pillow` từ `requirements.txt`.
2. Gắn hook `panda-pet-sync` vào `%USERPROFILE%\.gemini\config\hooks.json` theo đúng đường dẫn trên máy bạn.
3. Tạo shortcut **Panda Bamboo Pet** ngoài Desktop.
4. Khởi động bé gấu trúc ngay lập tức!

> Những lần sau chỉ cần bấm shortcut ngoài Desktop hoặc `run_panda.bat`.

---

## 🛠 Tùy chỉnh theo ý thích

- **Đổi hình ảnh / skin:** Thay các file PNG trong `sprites_hq/` (`idle.png`, `coding.png`, `happy.png`, `eating.png`, `thinking.png`, `sleepy.png`).
- **Đổi câu thoại:** Chỉnh `PET_MESSAGES`, `FEED_MESSAGES`, `IDLE_CHIRPS` trong `pet.py` và các pool câu thoại trong `hook_bridge.py`.
- **Gọi đổi mood từ script khác:**
  ```powershell
  python set_mood.py coding "Đang gõ code nè!"
  python set_mood.py happy "Xong rồi!" --duration 5
  ```
  Hoặc `POST http://127.0.0.1:47821/state` với JSON:
  ```json
  {"mood": "coding", "message": "Đang sửa app.py 💻", "duration": 0}
  ```
- **Gỡ hook Antigravity:**
  ```powershell
  python setup_hooks.py --remove
  ```

---

## 📁 Cấu trúc thư mục

| File / Thư mục | Vai trò |
| --- | --- |
| `pet.py` | App desktop pet chính (giao diện, particles, XP/Level, Pomodoro, HTTP API). |
| `sprites.py` | Loader ảnh pixel-art + tạo frame nhún nhảy / đi bộ / ăn mừng. |
| `sprites_hq/` | Bộ ảnh pixel-art gấu trúc 6 tư thế gốc + `_preview_light.png`. |
| `skins/sloth/` | Bộ ảnh pixel-art Lười Đôi Chill 6 tư thế gốc + `_preview_light.png`. |
| `hook_bridge.py` | Cầu nối nhanh dịch sự kiện Antigravity → mood + bong bóng chat. |
| `set_mood.py` | CLI đổi trạng thái pet thủ công. |
| `setup.bat` | Trình cài đặt 1-click cho Windows. |
| `setup_hooks.py` | Tự đăng ký / gỡ bỏ hook `panda-pet-sync` trong `hooks.json`. |
| `run_panda.bat` | Chạy ngầm không hiện cửa sổ console (`pythonw.exe`). |
| `prepare_sprites.py` | Script tiện ích cắt & lọc nền trong suốt từ sprite sheet. |
