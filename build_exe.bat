@echo off
setlocal
cd /d "%~dp0"

if not exist .venv\Scripts\python.exe (
    echo Ambiente virtual nao encontrado. Execute executar_programa.bat primeiro.
    exit /b 1
)

.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-build.txt
if errorlevel 1 exit /b 1

.venv\Scripts\python.exe -m PyInstaller ^
  --noconfirm ^
  --clean ^
  --onefile ^
  --windowed ^
  --name KEITHLEY_OTA_v2.0.0 ^
  --icon assets\keithley_ota.ico ^
  --add-data "assets\keithley_ota.ico;assets" ^
  --version-file version_info.txt ^
  main.py

if errorlevel 1 exit /b 1
echo Executavel criado em dist\KEITHLEY_OTA_v2.0.0.exe
