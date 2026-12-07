@echo off
chcp 65001 >nul
setlocal EnableExtensions
cd /d "%~dp0"
title ShortsForge
set "ROOT=%~dp0"

rem Cho phien nay thay cac chuong trinh vua cai (winget, agy)
set "PATH=%LOCALAPPDATA%\Microsoft\WinGet\Links;%LOCALAPPDATA%\agy\bin;%PATH%"
rem transformers tu tai kernel can triton (khong co tren Windows): tat di
set "USE_HUB_KERNELS=NO"
rem Python in chu tieng Viet khong bi loi bang ma tren Windows
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"

echo ==========================================================
echo   ShortsForge  -  lan dau se tu cai dat, mat 10-20 phut
echo ==========================================================
echo.

set "HAS_WINGET=0"
where winget >nul 2>nul && set "HAS_WINGET=1"

rem ---------------------------------------------------------- 1. Python 3.11
:python
set "PYEXE="
for /f "delims=" %%i in ('py -3.11 -c "import sys;print(sys.executable)" 2^>nul') do set "PYEXE=%%i"
if not defined PYEXE if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" set "PYEXE=%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
if defined PYEXE goto python_ok
if "%PY_TRIED%"=="1" goto python_fail
set "PY_TRIED=1"
if "%HAS_WINGET%"=="0" goto python_fail
echo [1/7] Dang cai Python 3.11 ...
winget install -e --id Python.Python.3.11 --scope user --silent --accept-package-agreements --accept-source-agreements
goto python
:python_fail
echo [LOI] Khong tu cai duoc Python 3.11.
echo       Tai o https://www.python.org/downloads/release/python-3119/ , cai xong chay lai file nay.
goto end_fail
:python_ok
echo [1/7] Python 3.11: OK

rem ---------------------------------------------------------- 2. ffmpeg
:ffmpeg
for /d %%d in ("%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg*") do for /d %%e in ("%%d\ffmpeg-*") do set "PATH=%%e\bin;%PATH%"
where ffmpeg >nul 2>nul && goto ffmpeg_ok
if "%FF_TRIED%"=="1" goto ffmpeg_fail
set "FF_TRIED=1"
if "%HAS_WINGET%"=="0" goto ffmpeg_fail
echo [2/7] Dang cai ffmpeg ...
winget install -e --id Gyan.FFmpeg --silent --accept-package-agreements --accept-source-agreements
goto ffmpeg
:ffmpeg_fail
echo [LOI] Khong tu cai duoc ffmpeg. Mo cmd, go: winget install Gyan.FFmpeg , roi chay lai file nay.
goto end_fail
:ffmpeg_ok
echo [2/7] ffmpeg: OK

rem ---------------------------------------------------------- 3. agy (Antigravity CLI)
:agy
where agy >nul 2>nul && goto agy_ok
if "%AGY_TRIED%"=="1" goto agy_fail
set "AGY_TRIED=1"
echo [3/7] Dang cai Antigravity CLI (agy) ...
powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://antigravity.google/cli/install.ps1 | iex"
where agy >nul 2>nul && goto agy_ok
if "%HAS_WINGET%"=="1" winget install -e --id Google.AntigravityCLI --silent --accept-package-agreements --accept-source-agreements
goto agy
:agy_fail
echo [LOI] Khong tu cai duoc agy. Xem huong dan cai o https://antigravity.google/docs/cli/install
goto end_fail
:agy_ok
echo [3/7] agy: OK

rem ---------------------------------------------------------- 4. Dang nhap agy (mot lan)
if exist "%ROOT%.agy_login_ok" goto login_ok
echo.
echo [4/7] DANG NHAP AGY (chi lam mot lan)
echo       Mot cua so agy se mo ra. Dang nhap bang tai khoan Google theo huong dan.
echo       Dang nhap xong thi DONG cua so agy do, quay lai day va bam phim bat ky.
start "Dang nhap agy" cmd /k agy
pause
echo ok> "%ROOT%.agy_login_ok"
:login_ok
echo [4/7] agy da dang nhap

rem ---------------------------------------------------------- 5. Moi truong Python + thu vien
if exist ".venv\Scripts\python.exe" goto venv_ok
echo [5/7] Tao moi truong .venv ...
"%PYEXE%" -m venv .venv
if errorlevel 1 goto venv_fail
:venv_ok
set "VPY=%ROOT%.venv\Scripts\python.exe"

rem Card doi cu (GTX 10xx, compute < 7.5) can PyTorch ban CUDA 12.6; RTX 20xx tro len dung 12.8
set "TORCH_INDEX=https://download.pytorch.org/whl/cu126"
for /f "delims=" %%i in ('call "%PYEXE%" scripts\check_torch.py index 2^>nul') do set "TORCH_INDEX=%%i"
echo [5/7] Ban PyTorch cho card nay: %TORCH_INDEX%

set "NEED_INSTALL=1"
if exist ".venv\installed.ok" fc /b requirements.txt ".venv\installed.ok" >nul 2>nul && set "NEED_INSTALL=0"
if "%NEED_INSTALL%"=="0" goto torch_check

echo [5/7] Cai thu vien (PyTorch CUDA, OmniVoice, Gradio) - lau nhat o buoc nay ...
"%VPY%" -m pip install --upgrade pip
"%VPY%" -m pip install torch==2.8.0 torchaudio==2.8.0 --index-url %TORCH_INDEX%
if errorlevel 1 goto pip_fail
"%VPY%" -m pip install -r requirements.txt
if errorlevel 1 goto pip_fail

:torch_check
"%VPY%" scripts\check_torch.py verify
if not errorlevel 1 goto torch_ok
echo [5/7] PyTorch dang cai khong hop voi card, cai lai ban %TORCH_INDEX% ...
"%VPY%" -m pip install --force-reinstall --no-deps torch==2.8.0 torchaudio==2.8.0 --index-url %TORCH_INDEX%
if errorlevel 1 goto pip_fail
"%VPY%" scripts\check_torch.py verify
if errorlevel 1 echo [!] PyTorch van chua dung duoc GPU. Cap nhat driver NVIDIA roi chay lai file nay.
:torch_ok
copy /y requirements.txt ".venv\installed.ok" >nul
echo [5/7] Thu vien: OK

where nvidia-smi >nul 2>nul || echo [!] Khong thay nvidia-smi. Cap nhat driver NVIDIA neu OmniVoice bao loi GPU.

rem ---------------------------------------------------------- 6. Font
echo [6/7] Kiem tra font ...
"%VPY%" scripts\download_fonts.py
if errorlevel 1 echo [!] Thieu mot so font. Chay lai file nay khi co mang.

rem ---------------------------------------------------------- 7. Mo giao dien
echo [7/7] Mo giao dien tai http://127.0.0.1:7860
echo       Lan dau: vao tab "Tao giong doc" de tao giong truoc khi lam video.
echo       Dong cua so nay de tat ShortsForge.
echo.
"%VPY%" app.py
if errorlevel 1 goto end_fail
exit /b 0

:venv_fail
echo [LOI] Khong tao duoc moi truong .venv
goto end_fail
:pip_fail
echo [LOI] Cai thu vien that bai. Kiem tra mang roi chay lai file nay.
goto end_fail
:end_fail
echo.
pause
exit /b 1
