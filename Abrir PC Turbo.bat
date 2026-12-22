@echo off
cd /d "%~dp0"
rem Abre o PC Turbo com o Python instalado (o Windows nao tem programa associado a arquivos .py).
py -3 "PC_Turbo_v6.py" > abrir_log.txt 2>&1
if errorlevel 1 (
  echo O PC Turbo nao abriu. Detalhes em abrir_log.txt
  pause
)
