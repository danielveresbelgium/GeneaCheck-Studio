@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\pythonw.exe call Install.bat
start "" ".venv\Scripts\pythonw.exe" main.py
