# Image cho dev (và deploy sau này ở tuần 4).
# Base: python:3.13-slim — bản nhỏ gọn của Python chính thức.
FROM python:3.13-slim

# Không sinh file .pyc rác + log hiện tức thì (chuẩn khi chạy trong container)
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /workspace

# Cài thư viện TRƯỚC, copy code SAU
# → sửa code không phải build lại layer cài thư viện (giống cache go modules bạn đã biết)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Khi DEV: code được mount bằng volume (xem docker-compose.yml), không COPY vào image.
# Khi DEPLOY (tuần 4): sẽ thêm `COPY . .` + lệnh chạy FastAPI ở đây.
CMD ["bash"]
