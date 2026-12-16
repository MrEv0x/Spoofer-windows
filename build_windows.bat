@echo off
setlocal
py -3.11 -m venv .venv
call .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install pyinstaller
pyinstaller --noconfirm --clean --onefile --windowed --name CUSTOM-Frost --collect-all PySide6 main.py
echo.
echo Build complete: dist\CUSTOM-Frost.exe
pause
