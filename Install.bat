@echo off
cd /d "%~dp0"
where uv >nul 2>nul
if errorlevel 1 (
  py -3.14 -m venv .venv || exit /b 1
  .venv\Scripts\python.exe -m pip install -r requirements.txt
) else (
  if not exist .venv\Scripts\python.exe uv venv --python 3.14 .venv
  uv pip install --python .venv\Scripts\python.exe -r requirements.txt
)
