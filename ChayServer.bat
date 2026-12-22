@echo off
chcp 65001 >nul
setlocal EnableExtensions
cd /d "%~dp0"
title ShortsForge server

rem ================= Cai dat (sua o day) =================
rem Cong cua giao dien
set "SHORTSFORGE_PORT=7860"
rem 0 = chi may nay mo duoc; 1 = may khac / dien thoai cung mang wifi cung mo duoc
set "LAN=0"
rem 1 = tu mo trinh duyet khi server chay; 0 = khong mo
set "SHORTSFORGE_BROWSER=1"
rem ======================================================

set "PATH=%LOCALAPPDATA%\Microsoft\WinGet\Links;%LOCALAPPDATA%\agy\bin;%PATH%"
set "USE_HUB_KERNELS=NO"
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
set "VPY=%~dp0.venv\Scripts\python.exe"

if not exist "%VPY%" (
    echo [LOI] Chua cai dat. Bam dup ShortsForge.bat mot lan de cai, roi dung file nay.
    pause
    exit /b 1
)

set "SHORTSFORGE_HOST=127.0.0.1"
if "%LAN%"=="1" set "SHORTSFORGE_HOST=0.0.0.0"

echo ==========================================================
echo   ShortsForge server
echo   May nay mo: http://127.0.0.1:%SHORTSFORGE_PORT%
if "%LAN%"=="1" (
    echo   May khac cung mang mo: http://DIA-CHI-IP-MAY-NAY:%SHORTSFORGE_PORT%
    for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /c:"IPv4"') do echo       IP may nay:%%a
    echo   Lan dau Windows co the hoi cho phep mang: chon Allow / Cho phep.
)
echo   Dong cua so nay de tat server. Server loi thi tu chay lai.
echo ==========================================================
echo.

:loop
"%VPY%" app.py
if errorlevel 1 (
    echo.
    echo [!] Server dung vi loi. Xem logs\errors.log. Chay lai sau 5 giay...
    set "SHORTSFORGE_BROWSER=0"
    timeout /t 5 /nobreak >nul
    goto loop
)
exit /b 0
