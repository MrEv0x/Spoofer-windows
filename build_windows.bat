@echo off
setlocal
cd /d "%~dp0"

py -3.11 -m venv .venv
if errorlevel 1 goto :error
call .venv\Scripts\activate
if errorlevel 1 goto :error

python -m pip install --upgrade pip
if errorlevel 1 goto :error
python -m pip install -r requirements.txt pyinstaller
if errorlevel 1 goto :error

python tools\generate_icon.py
if errorlevel 1 goto :error

python -c "import ui, core; print('SOURCE_IMPORTS_OK')"
if errorlevel 1 goto :error
python -m unittest discover -s tests -v
if errorlevel 1 goto :error

python -m PyInstaller --noconfirm --clean --onefile --windowed ^
  --name FROST-SPOOFER ^
  --paths "%CD%" ^
  --icon "assets\frost-spoofer.ico" ^
  --add-data "assets;assets" ^
  --hidden-import ui ^
  --hidden-import core ^
  --collect-all PySide6 ^
  main.py
if errorlevel 1 goto :error

set QT_QPA_PLATFORM=offscreen
dist\FROST-SPOOFER.exe --self-test
if errorlevel 1 goto :error

echo.
echo Build and smoke test complete: dist\FROST-SPOOFER.exe
pause
exit /b 0

:error
echo.
echo BUILD FAILED. Review the error above.
pause
exit /b 1
