@echo off
setlocal
REM Windows: Python Launcher + el mismo script que Mac/Linux.
cd /d "%~dp0\.."
where py >nul 2>&1
if %ERRORLEVEL%==0 (
  py -3.13 -c "import sys" >nul 2>&1
  if %ERRORLEVEL%==0 (
    py -3.13 scripts\dev_up.py %*
    exit /b %ERRORLEVEL%
  )
  py -3 scripts\dev_up.py %*
  exit /b %ERRORLEVEL%
)
where python >nul 2>&1
if %ERRORLEVEL%==0 (
  python scripts\dev_up.py %*
  exit /b %ERRORLEVEL%
)
echo No encuentro Python. Instala 3.13 desde https://www.python.org/downloads/windows/ ^(marca "Add python.exe to PATH"^).
exit /b 1
