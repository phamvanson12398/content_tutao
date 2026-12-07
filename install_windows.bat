@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
echo === ShortsForge: cai dat cho Windows + card NVIDIA ===

py -3.11 --version >nul 2>nul && (set PY=py -3.11) || (set PY=python)
%PY% --version || (echo [LOI] Chua co Python 3.11. Tai o https://www.python.org/downloads/ va tick "Add to PATH". & pause & exit /b 1)

if not exist .venv (
  echo --- Tao moi truong ao .venv
  %PY% -m venv .venv || (echo [LOI] Khong tao duoc .venv & pause & exit /b 1)
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip

echo --- Cai PyTorch ban CUDA 12.8 (cho card NVIDIA)
pip install torch==2.8.0 torchaudio==2.8.0 --index-url https://download.pytorch.org/whl/cu128 || (echo [LOI] Cai PyTorch that bai & pause & exit /b 1)

echo --- Cai thu vien
pip install -r requirements.txt || (echo [LOI] Cai thu vien that bai & pause & exit /b 1)

echo --- Tai font
python scripts\download_fonts.py

where ffmpeg >nul 2>nul || (
  echo --- Chua co ffmpeg, cai bang winget
  winget install --id Gyan.FFmpeg -e --accept-source-agreements --accept-package-agreements
  echo [!] Cai xong ffmpeg thi DONG cua so nay va mo lai de PATH cap nhat.
)

echo.
echo --- Kiem tra
python cli.py check
echo.
echo Neu agy bao THIEU: cai Antigravity CLI, mo cmd, go "agy" va dang nhap Google mot lan.
echo Tao giong doc: python scripts\make_voice.py --help
echo Chay giao dien: run.bat
pause
