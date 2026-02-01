# Chạy SRT Manager bằng Docker

## Yêu cầu

- Docker (và Docker Compose nếu dùng compose)
- Trên Windows: Docker Desktop với WSL2 (ứng dụng có GUI, hiển thị qua X server hoặc chạy headless)

## Build image

```bash
docker build -t srt-manager .
```

## Chạy container

### Cách 1: Docker Compose (khuyến nghị)

```bash
docker compose up --build
```

Chạy nền:

```bash
docker compose up -d --build
```

### Cách 2: Docker run

```bash
docker run -it --rm --name srt-manager srt-manager
```

## Lưu ý

- Ứng dụng dùng **tkinter** (GUI) và **Selenium + Chrome**. Trong Docker, GUI chạy trên display ảo (Xvfb). Để **xem giao diện** từ container:
  - **Linux**: Chạy với X11 forwarding:  
    `docker run -it --rm -e DISPLAY=$DISPLAY -v /tmp/.X11-unix:/tmp/.X11-unix srt-manager`
  - **Windows/Mac**: Cần X server (ví dụ VcXsrv, XQuartz) và cấu hình DISPLAY tương ứng.

- File tải về (subtitle) mặc định nằm trong volume `srt-data` hoặc thư mục trong container. Để lưu ra thư mục máy host, mount volume:

  ```bash
  docker run -it --rm -v C:\Downloads:/root/Downloads srt-manager
  ```

  (Điều chỉnh đường dẫn theo OS: Linux/Mac dùng `/home/user/Downloads`.)

## Cấu trúc

- `Dockerfile`: Image Python 3.11 + tkinter + Chrome + Xvfb
- `requirements-docker.txt`: Chỉ selenium và webdriver-manager (không PyInstaller)
- `docker-compose.yml`: Định nghĩa service và volume
