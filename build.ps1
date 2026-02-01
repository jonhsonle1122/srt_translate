# Script build file exe cho SRT Manager
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Building SRT Manager EXE file..." -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Kiểm tra xem PyInstaller đã được cài đặt chưa
try {
    python -c "import PyInstaller" 2>$null
    if ($LASTEXITCODE -ne 0) {
        throw "PyInstaller not installed"
    }
} catch {
    Write-Host "PyInstaller chua duoc cai dat. Dang cai dat..." -ForegroundColor Yellow
    pip install pyinstaller
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Loi khi cai dat PyInstaller!" -ForegroundColor Red
        Read-Host "Nhan Enter de thoat"
        exit 1
    }
}

Write-Host ""
Write-Host "Dang build file exe..." -ForegroundColor Green
Write-Host ""

# Xóa thư mục build và dist cũ nếu có
if (Test-Path "build") {
    Remove-Item -Recurse -Force "build"
    Write-Host "Da xoa thu muc build cu" -ForegroundColor Gray
}
if (Test-Path "dist") {
    Remove-Item -Recurse -Force "dist"
    Write-Host "Da xoa thu muc dist cu" -ForegroundColor Gray
}
if (Test-Path "srt_manager.spec") {
    Remove-Item -Force "srt_manager.spec"
    Write-Host "Da xoa file spec cu" -ForegroundColor Gray
}

# Build file exe với PyInstaller
Write-Host "Dang chay PyInstaller..." -ForegroundColor Yellow

python -m PyInstaller --onefile `
    --windowed `
    --name "SRT_Manager" `
    --hidden-import=selenium `
    --hidden-import=webdriver_manager `
    --hidden-import=tkinter `
    --hidden-import=tkinter.ttk `
    --hidden-import=tkinter.filedialog `
    --hidden-import=tkinter.messagebox `
    --collect-all selenium `
    --collect-all webdriver_manager `
    srt_manager.py

if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "========================================" -ForegroundColor Red
    Write-Host "Build that bai!" -ForegroundColor Red
    Write-Host "========================================" -ForegroundColor Red
    Read-Host "Nhan Enter de thoat"
    exit 1
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "Build thanh cong!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "File exe duoc tao trong thu muc: dist\SRT_Manager.exe" -ForegroundColor Cyan
Write-Host ""
Read-Host "Nhan Enter de thoat"
