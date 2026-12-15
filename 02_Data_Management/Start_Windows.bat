@echo off
setlocal
cd /d "%~dp0"
if errorlevel 1 goto error

rem Keep Python dependencies outside deep OneDrive/Git paths.
if not defined LOCALAPPDATA goto error
set "VENV_DIR=%LOCALAPPDATA%\AutoKarte\venv"
set "PYTHON=%VENV_DIR%\Scripts\python.exe"
echo Python-Umgebung: "%VENV_DIR%"

if exist "%PYTHON%" goto install
py -3 -m venv "%VENV_DIR%"
if errorlevel 1 goto error
if not exist "%PYTHON%" goto error

:install
"%PYTHON%" -m pip install -r "%~dp0requirements.txt"
if errorlevel 1 goto error

rem Check the native DLL imports before starting the browser.
"%PYTHON%" -c "import pandas; import pyarrow.compute; import streamlit"
if errorlevel 1 goto import_error

"%PYTHON%" -m streamlit run "%~dp0app.py" --server.address 127.0.0.1
if errorlevel 1 goto error
exit /b 0

:import_error
echo Python-Bibliotheken konnten nicht geladen werden.
echo Bei erneuten DLL-Fehlern die externe venv nach Beenden der Anwendung neu erstellen.
goto error

:error
echo Start fehlgeschlagen. Python 3.11 oder 3.12 und Internetverbindung pruefen.
echo Die Datenbank und das Git-Repository wurden vom Startskript nicht veraendert.
pause
exit /b 1
