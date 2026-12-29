@echo off
chcp 65001 >nul
title Teste do PC Turbo na maquina virtual
net session >nul 2>&1
if errorlevel 1 (
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
  exit /b
)
cd /d "%~dp0.."
set PYTHONUTF8=1
py -3 tools\teste_admin.py
echo.
pause
