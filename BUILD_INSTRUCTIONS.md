# Hướng dẫn Build File EXE

## Yêu cầu
- Python 3.7 trở lên
- Đã cài đặt các thư viện trong `requirements.txt`

## Cách build

### Cách 1: Sử dụng script tự động (Khuyến nghị)

**Windows (PowerShell):**
```powershell
.\build.ps1
```

**Windows (Command Prompt):**
```cmd
build.bat
```

### Cách 2: Build thủ công

1. Cài đặt PyInstaller:
```bash
pip install pyinstaller
```

2. Build file exe:
```bash
pyinstaller --onefile --windowed --name "SRT_Manager" --hidden-import=selenium --hidden-import=webdriver_manager --collect-all selenium --collect-all webdriver_manager srt_manager.py
```

## Kết quả

File exe sẽ được tạo trong thư mục `dist\SRT_Manager.exe`

## Lưu ý

- File exe sẽ có kích thước lớn (khoảng 50-100MB) vì bao gồm cả Python runtime và các thư viện
- Lần đầu chạy file exe có thể hơi chậm do giải nén
- Nếu gặp lỗi, thử build lại hoặc kiểm tra các thư viện đã được cài đặt đầy đủ chưa

## Tùy chọn build nâng cao

Nếu muốn tùy chỉnh thêm, có thể tạo file `.spec`:

```bash
pyinstaller --onefile --windowed srt_manager.py
```

Sau đó chỉnh sửa file `srt_manager.spec` và build lại:
```bash
pyinstaller srt_manager.spec
```
