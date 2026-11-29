@echo off
setlocal
echo ============================================================
echo   StudentLife Desktop Client - Dong goi StudentLife.exe
echo ============================================================

cd /d "%~dp0"

if exist ".venv\Scripts\python.exe" (
    set PYTHON_EXE=.venv\Scripts\python.exe
) else (
    set PYTHON_EXE=python
)

echo [1/3] Kiem tra va cai dat thu vien Client + PyInstaller...
%PYTHON_EXE% -m pip install -r client\requirements.txt pyinstaller
if errorlevel 1 (
    echo [LOI] Khong the cai dat dependencies.
    exit /b 1
)

echo [2/3] Dong goi ung dung Desktop bang PyInstaller...
%PYTHON_EXE% -m PyInstaller ^
    --noconfirm ^
    --onefile ^
    --windowed ^
    --name StudentLife ^
    --collect-all customtkinter ^
    --paths client ^
    client\main_client.py

if errorlevel 1 (
    echo [LOI] Dong goi that bai!
    exit /b 1
)

echo [3/3] Hoan tat! File chay doc lap nam tai: dist\StudentLife.exe
pause
