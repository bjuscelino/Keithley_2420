@echo off
setlocal
cd /d "%~dp0"

echo ========================================
echo KEITHLEY Organic Thin-Film Analyzer - Keithley 2420 Python
echo ========================================

where py >nul 2>nul
if %errorlevel%==0 (
    set PY=py -3
) else (
    set PY=python
)

if not exist .venv (
    echo Criando ambiente virtual...
    %PY% -m venv .venv
    if errorlevel 1 goto ERRO
)

echo Instalando/atualizando requisitos...
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto ERRO

echo Iniciando KEITHLEY Organic Thin-Film Analyzer...
.venv\Scripts\python.exe main.py
exit /b 0

:ERRO
echo Falha ao preparar ou executar o programa.
pause
exit /b 1
