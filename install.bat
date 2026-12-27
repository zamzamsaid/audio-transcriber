@echo off
rem Usage: install.bat [auto, cpu, cu126 or cu128]
setlocal
cd /d "%~dp0"

set "BUILD=%~1"
if "%BUILD%"=="" set "BUILD=auto"

set "PY="
for %%V in (3.12 3.11 3.13) do (
  if not defined PY (
    py -%%V -c "import sys" >nul 2>&1 && set "PY=py -%%V"
  )
)
if not defined PY (
  python -c "import sys; sys.exit(not (3,11) <= sys.version_info[:2] <= (3,13))" >nul 2>&1 && set "PY=python"
)
if not defined PY (
  echo Python 3.11, 3.12 or 3.13 ^(64-bit^) is needed: https://www.python.org/downloads/
  goto failed
)

%PY% -m venv .venv || goto failed
.venv\Scripts\python -m pip install --upgrade pip || goto failed

if /i "%BUILD%"=="auto" (
  set "BUILD=cpu"
  nvidia-smi >nul 2>&1 && set "BUILD=cu128"
)
echo Installing the %BUILD% build of torch
.venv\Scripts\python -m pip install torch==2.8.0 torchaudio==2.8.0 --index-url https://download.pytorch.org/whl/%BUILD% || goto failed
.venv\Scripts\python -m pip install -r requirements.txt -c constraints.txt || goto failed

if not exist .env copy .env.example .env >nul
echo.
echo Done. Start the app with run.bat
pause
exit /b 0

:failed
echo.
echo Installation stopped. Read the message above, and see Troubleshooting in README.md
pause
exit /b 1
