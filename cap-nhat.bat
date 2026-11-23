@echo off
chcp 65001 >nul
title Cap nhat Nganh Hang Laptop-IT
cd /d "%~dp0"

echo ============================================================
echo   CAP NHAT NGANH HANG LAPTOP-IT (du lieu that)
echo   Chi doc du lieu, tao file HTML + PDF ngoai repo. Khong commit, khong push.
echo ============================================================
echo.

if not exist "cau-hinh.json" (
  echo [LOI] Chua co file cau-hinh.json.
  echo       Hay copy cau-hinh.example.json thanh cau-hinh.json va sua duong dan.
  goto :ket_thuc
)

where python >nul 2>nul
if errorlevel 1 (
  echo [LOI] Chua cai Python. Tai tai https://www.python.org/downloads/
  goto :ket_thuc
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

python -I scripts\xu_ly_du_lieu.py --cau-hinh cau-hinh.json --mo
if errorlevel 1 (
  echo.
  echo [LOI] Cap nhat KHONG thanh cong. Xem thong bao o tren.
  goto :ket_thuc
)

:ket_thuc
echo.
pause
