@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe call Install.bat
.venv\Scripts\python.exe -m PyInstaller --version >nul 2>nul
if errorlevel 1 (
  where uv >nul 2>nul
  if errorlevel 1 (
    .venv\Scripts\python.exe -m pip install pyinstaller==6.22.3 || exit /b 1
  ) else (
    uv pip install --python .venv\Scripts\python.exe pyinstaller==6.22.3 || exit /b 1
  )
)
.venv\Scripts\python.exe -m PyInstaller --add-data "app/legacy.json:app" --add-data "app/reference.json:app" --distpath dist\0.8.0 --add-data "examples/welcome.ged:examples" --collect-all pypdfium2_raw --collect-data docx --icon assets/geneacheck.ico --version-file version_info.txt --add-data "assets/geneacheck.ico:assets" --windowed --onedir --name GeneaCheck --log-level WARN main.py || exit /b 1
xcopy /I /Y locales\*.json dist\0.8.0\GeneaCheck\locales\
