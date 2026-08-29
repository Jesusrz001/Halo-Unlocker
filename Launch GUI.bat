@echo off
setlocal
cd /d "%~dp0"

:: Check if Python is available
where python >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo [ERROR] Python 3 no fue encontrado en el PATH de Windows.
    echo Por favor instala Python 3 desde https://www.python.org/ y marca la casilla "Add python.exe to PATH".
    echo.
    pause
    exit /b 1
)

:: Launch the graphical user interface
start "" python "%~dp0unlock.py" gui %*
