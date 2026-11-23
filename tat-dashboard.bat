@echo off
chcp 65001 >nul
rem Tat may chu dashboard dang chay an (link http://localhost:8717 se khong mo duoc nua)
powershell -NoProfile -Command "$p = Get-CimInstance Win32_Process -Filter \"Name like 'python%%'\" | Where-Object { $_.CommandLine -like '*may_chu.py*' }; if ($p) { $p | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }; 'Da tat may chu dashboard.' } else { 'May chu dashboard khong chay.' }"
pause
