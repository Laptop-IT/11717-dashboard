@echo off
chcp 65001 >nul
title Nguoi xem dashboard Laptop-IT
cd /d "%~dp0"
python -I scripts\nguoi_xem.py
echo.
echo Bam phim bat ky de dong cua so...
pause >nul
