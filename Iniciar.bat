@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto install
where py >nul 2>&1
if errorlevel 1 goto usepython
py -3 -m venv .venv
if errorlevel 1 goto fail
goto install
:usepython
python -m venv .venv
if errorlevel 1 goto fail
:install
".venv\Scripts\python.exe" -c "import flask, pytest" >nul 2>&1
if not errorlevel 1 goto ready
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fail
:ready
echo Abra http://127.0.0.1:5000 no navegador. Use Ctrl+C para encerrar.
".venv\Scripts\python.exe" app.py
if errorlevel 1 goto fail
exit /b 0
:fail
echo Confira a instalacao do Python, a conexao e o README.md.
pause
exit /b 1
