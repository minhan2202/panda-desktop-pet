@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ========================================
echo   Panda ^& Bamboo Desktop Pet - Setup
echo ========================================
echo.

where python >nul 2>&1
if errorlevel 1 (
    echo [!] Khong tim thay Python.
    echo     Vui long cai Python 3.9+ tu https://www.python.org/downloads/
    echo     (nho tich chon "Add Python to PATH").
    pause
    exit /b 1
)

echo [1/4] Cai dat thu vien Pillow...
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo [!] Loi khi cai dat Pillow. Vui long thu lai.
    pause
    exit /b 1
)

echo.
echo [2/4] Dang ky Antigravity real-time hooks...
python setup_hooks.py

echo.
echo [3/4] Tao shortcut tren Desktop...
powershell -NoProfile -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut([Environment]::GetFolderPath('Desktop') + '\Panda Bamboo Pet.lnk'); $s.TargetPath = '%~dp0run_panda.bat'; $s.WorkingDirectory = '%~dp0'; $s.Save()"

echo.
echo [4/4] Khoi dong Panda Bamboo Pet...
start "" pythonw.exe "%~dp0pet.py"

echo.
echo [OK] Hoan tat! Be gau truc da xuat hien o goc man hinh.
timeout /t 4 >nul
