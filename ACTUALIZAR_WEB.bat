@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================================
echo   CH IGUALADA INFANTIL FEMENI A - SINCRONIZADOR ISQUAD
echo ============================================================
echo.
python scripts\update_data.py
echo.
pause
