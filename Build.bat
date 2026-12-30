@echo off
cd /d "%~dp0"
if not defined GC_PATCHED_SSL (
  echo Set GC_PATCHED_SSL to the patched build per SOURCE-ACCESS.md
  exit /b 1
)
if not defined GC_PYTHON set "GC_PYTHON=.venv\Scripts\python.exe"
if not exist "%GC_PYTHON%" call Install.bat
"%GC_PYTHON%" -B check_docs.py || exit /b 1
"%GC_PYTHON%" -m PyInstaller --version >nul 2>nul
if errorlevel 1 (
  where uv >nul 2>nul
  if errorlevel 1 (
    "%GC_PYTHON%" -m pip install pyinstaller==6.22.3 || exit /b 1
  ) else (
    uv pip install --python .venv\Scripts\python.exe pyinstaller==6.22.3 || exit /b 1
  )
)
"%GC_PYTHON%" -m PyInstaller --noconfirm --distpath dist\1.0.5 --log-level WARN GeneaCheck.spec || exit /b 1
set "OUT=dist\1.0.5\GeneaCheck"
xcopy /I /Y locales\*.json "%OUT%\locales\" || exit /b 1
xcopy /I /Y assets\geneacheck.png "%OUT%\assets\"
xcopy /I /Y docs\core-api\*.md "%OUT%\docs\core-api\" || exit /b 1
copy /Y docs\core-api\example.py "%OUT%\docs\core-api\" >nul
xcopy /I /Y screenshots\*.png "%OUT%\screenshots\" || exit /b 1
copy /Y screenshots\README.md "%OUT%\screenshots\" >nul || exit /b 1
xcopy /I /Y docs\screens\*.png "%OUT%\docs\screens\" || exit /b 1
xcopy /E /I /Y docs\cli "%OUT%\docs\cli" || exit /b 1
xcopy /E /I /Y docs\mcp "%OUT%\docs\mcp" || exit /b 1
xcopy /E /I /Y notices "%OUT%\notices" || exit /b 1
copy /Y docs\identity.md "%OUT%\docs\" >nul || exit /b 1
for %%F in (ROADMAP.md README.md TRANSLATING.md SECURITY.md LICENSE THIRD_PARTY.md USER_GUIDE.md HANDLEIDING.md RELEASE_NOTES.md THIRD_PARTY_NOTICES.md QUICKSTART.md QUICKSTART-NL.md DEPENDENCIES.md requirements-lock.txt sbom.json CHANGELOG.md) do copy /Y %%F "%OUT%\" >nul


for /R "%OUT%\_internal" %%F in (vcruntime140*.dll msvcp140*.dll api-ms-win-*.dll ucrtbase.dll opengl32sw.dll) do if exist "%%F" del /q "%%F" || exit /b 1
for %%F in (SOURCE-ACCESS.md COMPONENTS.md Security-assessment.md) do copy /Y %%F "%OUT%\" >nul
for %%F in (libssl-3.dll libcrypto-3.dll) do copy /Y "%GC_PATCHED_SSL%\%%F" "%OUT%\_internal\%%F" >nul || exit /b 1
for %%F in (RELINK.md relink.py) do copy /Y %%F "%OUT%\" >nul
xcopy /E /I /Y Compliance "%OUT%\Compliance" || exit /b 1
