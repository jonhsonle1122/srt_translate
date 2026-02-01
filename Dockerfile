# Dockerfile cho SRT Manager - Ứng dụng GUI tkinter + Selenium Chrome
# Chạy với X11 forwarding (Linux) hoặc VNC để xem giao diện

FROM python:3.11-slim-bookworm

# Biến môi trường để tránh tương tác khi cài đặt
ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1

# Cài đặt dependencies: tkinter, Chrome/Chromium, và thư viện hệ thống
RUN apt-get update && apt-get install -y --no-install-recommends \
    # tkinter cần các gói sau
    python3-tk \
    # Chrome/Chromium và dependencies cho Selenium
    wget \
    gnupg \
    ca-certificates \
    fonts-liberation \
    libasound2 \
    libatk-bridge2.0-0 \
    libatk1.0-0 \
    libatspi2.0-0 \
    libcups2 \
    libdbus-1-3 \
    libdrm2 \
    libgbm1 \
    libgtk-3-0 \
    libnspr4 \
    libnss3 \
    libxcomposite1 \
    libxdamage1 \
    libxfixes3 \
    libxkbcommon0 \
    libxrandr2 \
    xdg-utils \
    # Virtual display cho GUI trong container (xvfb)
    xvfb \
    # Dọn dẹp
    && rm -rf /var/lib/apt/lists/*

# Cài đặt Google Chrome (stable)
RUN wget -q -O - https://dl.google.com/linux/linux_signing_key.pub | gpg --dearmor -o /usr/share/keyrings/google-linux-signing-key.gpg \
    && echo "deb [arch=amd64 signed-by=/usr/share/keyrings/google-linux-signing-key.gpg] http://dl.google.com/linux/chrome/deb/ stable main" > /etc/apt/sources.list.d/google-chrome.list \
    && apt-get update \
    && apt-get install -y --no-install-recommends google-chrome-stable \
    && rm -rf /var/lib/apt/lists/*

# Thư mục làm việc
WORKDIR /app

# Copy requirements cho Docker (không có PyInstaller)
COPY requirements-docker.txt .

RUN pip install --no-cache-dir -r requirements-docker.txt

# Copy mã nguồn
COPY srt_manager.py .

# Script khởi chạy: dùng xvfb để có display ảo cho tkinter
RUN echo '#!/bin/sh\n\
export DISPLAY=:99\n\
Xvfb :99 -screen 0 1024x768x24 &\n\
sleep 2\n\
exec python srt_manager.py "$@"' > /entrypoint.sh && chmod +x /entrypoint.sh

ENTRYPOINT ["/entrypoint.sh"]
CMD []
