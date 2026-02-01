@echo off
echo ========================================
echo Building SRT Manager EXE file...
echo ========================================
echo.

REM Kiểm tra xem PyInstaller đã được cài đặt chưa
python -c "import PyInstaller" 2>nul
if errorlevel 1 (
    echo PyInstaller chua duoc cai dat. Dang cai dat...
    pip install pyinstaller
    if errorlevel 1 (
        echo Loi khi cai dat PyInstaller!
        pause
        exit /b 1
    )
)

echo.
echo Dang build file exe...
echo.

REM Xóa thư mục build và dist cũ nếu có
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist srt_manager.spec del /q srt_manager.spec

REM Build file exe với PyInstaller
echo Dang chay PyInstaller...
python -m PyInstaller --onefile ^
    --windowed ^
    --name "SRT_Manager" ^
    --hidden-import=selenium ^
    --hidden-import=webdriver_manager ^
    --hidden-import=tkinter ^
    --hidden-import=tkinter.ttk ^
    --hidden-import=tkinter.filedialog ^
    --hidden-import=tkinter.messagebox ^
    --collect-all selenium ^
    --collect-all webdriver_manager ^
    srt_manager.py

if errorlevel 1 (
    echo.
    echo ========================================
    echo Build that bai!
    echo ========================================
    pause
    exit /b 1
)

echo.
echo ========================================
echo Build thanh cong!
echo ========================================
echo.
echo File exe duoc tao trong thu muc: dist\SRT_Manager.exe
echo.
pause
