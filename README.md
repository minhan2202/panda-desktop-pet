# Panda & Bamboo Desktop Pet 🐼🎋

Desktop pet pixel-art siêu nhẹ cho Windows, **đồng bộ trạng thái thời gian thực với Antigravity** (suy nghĩ, sửa file, chạy lệnh, gặp lỗi, ăn mừng khi xong việc).

![Preview](sprites_hq/_preview_light.png)

## ✨ Tính năng nổi bật

- **Cập nhật theo thời gian thực với Antigravity** qua Lifecycle Hooks (`hooks.json`):
  - Hiện **đúng ngữ cảnh đang làm** (tên file đang sửa/đọc, tóm tắt lệnh đang chạy, từ khóa tìm kiếm).
  - Tự đổi tư thế: `thinking`, `coding` (gõ laptop mini logo lá tre), `alert` (khi lỗi hoặc chờ bạn trả lời), `celebrate` (ăn mừng + confetti khi xong task).
- **Tương tác vui vẻ:**
  - **Kéo thả** đặt ở bất kỳ đâu, tự nhớ vị trí & cài đặt (`config.json`).
  - **Click trái** xoa đầu (nảy tim `♥` + `+5 XP`).
  - **Double-click** cho ăn tre (lá tre rơi + `+10 XP`).
  - **Click phải** mở menu:
    - 📊 Thống kê & Cấp độ (XP, Level, Streak ngày, số task xong/lỗi hôm nay)
    - 📝 Ghi chú nhanh (hiển thị câu bạn nhập ngay trên đầu bé)
    - 🍅 Pomodoro 25/5 & Nhắc nghỉ mắt `20-20-20`
    - 📏 Chỉnh kích thước (`120 / 160 / 200px`), độ mờ (`100 / 85 / 70%`), gắn mép màn hình (Peek Mode)
    - 🔊 Âm thanh dễ thương tùy chọn (`winsound`), tự đi dạo, tự ngủ, khởi động cùng Windows.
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
| `hook_bridge.py` | Cầu nối nhanh dịch sự kiện Antigravity → mood + bong bóng chat. |
| `set_mood.py` | CLI đổi trạng thái pet thủ công. |
| `setup.bat` | Trình cài đặt 1-click cho Windows. |
| `setup_hooks.py` | Tự đăng ký / gỡ bỏ hook `panda-pet-sync` trong `hooks.json`. |
| `run_panda.bat` | Chạy ngầm không hiện cửa sổ console (`pythonw.exe`). |
| `prepare_sprites.py` | Script tiện ích cắt & lọc nền trong suốt từ sprite sheet. |
