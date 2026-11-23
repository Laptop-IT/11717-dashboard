@echo off
chcp 65001 >nul
cd /d "%~dp0"

if not exist "cau-hinh.json" (
  echo [LOI] Chua co file cau-hinh.json.
  echo       Hay copy cau-hinh.example.json thanh cau-hinh.json va sua duong dan.
  pause
  exit /b 1
)

where pythonw >nul 2>nul
if errorlevel 1 (
  echo [LOI] Chua cai Python. Tai tai https://www.python.org/downloads/
  pause
  exit /b 1
)

python -c "import openpyxl" >nul 2>nul
if errorlevel 1 (
  echo Dang cai thu vien doc Excel ^(openpyxl^)...
  python -m pip install --user openpyxl
)

python -c "import cryptography, pypdf" >nul 2>nul
if errorlevel 1 (
  echo Dang cai thu vien khoa file ^(cryptography, pypdf^)...
  python -m pip install --user cryptography pypdf
)

rem Chay may chu AN trong nen (khong co cua so) va mo http://localhost:8717
rem Neu may chu da chay san thi chi mo trinh duyet. Them --khong-mo de khong mo trinh duyet (dung khi tu chay luc bat may).
start "" pythonw -I scripts\may_chu.py --cau-hinh cau-hinh.json %*
