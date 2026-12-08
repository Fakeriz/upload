@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
title Aktivasi Stack Free Trial Google AI Pro

set "PY="
if exist "%~dp0.venv\Scripts\python.exe" set "PY=%~dp0.venv\Scripts\python.exe"
if not defined PY for /f "delims=" %%I in ('where python.exe 2^>nul') do if not defined PY (
  "%%I" -c "import sys" >nul 2>&1 && set "PY=%%I"
)
if not defined PY if exist "%LOCALAPPDATA%\Programs\Python\Python313\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
if not defined PY if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not defined PY if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
if not defined PY if exist "C:\Python313\python.exe" set "PY=C:\Python313\python.exe"
if not defined PY if exist "C:\Python312\python.exe" set "PY=C:\Python312\python.exe"
if not defined PY if exist "E:\anaconda\python.exe" set "PY=E:\anaconda\python.exe"

if not defined PY (
  echo [!] Python tidak ditemukan. Mencoba pasang Python 3.12 lewat winget ...
  where winget >nul 2>&1 && winget install --id Python.Python.3.12 -e --silent --accept-source-agreements --accept-package-agreements
  if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
)
if not defined PY (
  echo [X] Python tidak ditemukan. Pasang Python 3.12 dan centang "Add python.exe to PATH".
  pause & exit /b 1
)

echo ============================================================
echo   Stack Free Trial Google AI Pro
echo ============================================================
echo.
echo   Otomatis saat dijalankan:
echo     1. Cek Python, pasang frida 16.x bila belum ada, cek apk & adb
echo     2. Deteksi IP/serial ADB + cek ROOT, Play Store, Google One
echo     3. Pindai semua SKU free trial Pro yang tersedia
echo     4. Buka SATU kasir dengan semua trial ditumpuk (Rp 0 / $0)
echo.
echo   Anda tetap klik [Langganan / Subscribe] DUA KALI secara manual.
echo   JANGAN putus internet saat layar "Sedang memproses".
echo ============================================================
echo.

"%PY%" "pro_trials.py"

echo.
pause
