@echo off
cd /d "%~dp0"
rem Gera dist_v6\PC_Turbo_6.exe e o instalador dist_v6\PC_Turbo_Setup_VERSAO.exe. Log completo em gerar_exe_log.txt.
set PY=py -3.14
%PY% --version >nul 2>&1 || set PY=py -3
echo Gerando o PC Turbo 6.exe... (pode levar 1 a 3 minutos)
(
  echo === python ===
  %PY% --version
  echo === testes ===
  %PY% PC_Turbo_v6.py --self-test
) > gerar_exe_log.txt 2>&1
if errorlevel 1 ( echo Os testes falharam. Nada foi gerado. Veja gerar_exe_log.txt & pause & exit /b 1 )
(
  echo === pyinstaller ===
  %PY% -m PyInstaller --version || %PY% -m pip install --user pyinstaller
  %PY% -m PyInstaller --noconfirm --clean --distpath dist_v6 --workpath build_v6 PC_Turbo_v6.spec
) >> gerar_exe_log.txt 2>&1
if not exist "dist_v6\PC_Turbo_6.exe" ( echo O build falhou. Veja gerar_exe_log.txt & pause & exit /b 1 )
echo Pronto: dist_v6\PC_Turbo_6.exe
%PY% tools\gerar_atualizacao.py >> gerar_exe_log.txt 2>&1
if exist "dist_v6\atualizacao.json" ( echo Pronto: dist_v6\atualizacao.json ) else ( echo O atualizacao.json nao foi gerado. Veja gerar_exe_log.txt )

rem ---- Instalador (Inno Setup 6, gratuito). Sem ele, instala uma vez so para este usuario pelo winget.
echo Gerando o instalador...
call :acha_iscc
if not defined ISCC (
  echo Instalando o Inno Setup, so na primeira vez...
  winget install --id JRSoftware.InnoSetup -e --scope user --silent --accept-package-agreements --accept-source-agreements >> gerar_exe_log.txt 2>&1
  call :acha_iscc
)
if not defined ISCC goto sem_iscc
for /f "delims=" %%v in ('%PY% -c "import sys; sys.path.insert(0, '.'); from pcturbo.core import VERSION; print(VERSION)"') do set VER=%%v
echo === instalador %VER% === >> gerar_exe_log.txt
"%ISCC%" /Q /DMyAppVersion=%VER% "installer\PC_Turbo_v6.iss" >> gerar_exe_log.txt 2>&1
if exist "dist_v6\PC_Turbo_Setup_%VER%.exe" ( echo Pronto: dist_v6\PC_Turbo_Setup_%VER%.exe ) else ( echo O instalador falhou. Veja gerar_exe_log.txt )
goto fim

:sem_iscc
echo Nao achei o Inno Setup. O .exe foi gerado; o instalador nao. Veja gerar_exe_log.txt

:fim
explorer dist_v6
pause
exit /b 0

:acha_iscc
set ISCC=
if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
exit /b 0
