# Python cho AI Engineer — `C:\learning\python`

**Mọi thứ chạy trong Docker. Windows KHÔNG cài Python.**

Lộ trình 30 ngày: xem `ROADMAP.md`. Bài học: `practice/dayXX/` (đề) + `practice/dayXX-solution/` (đáp án).

## Cấu trúc

```
python/
├── .devcontainer/devcontainer.json  # setup VS Code vào container (khuyên dùng)
├── Dockerfile                       # image Python 3.13-slim của project
├── docker-compose.yml               # dịch vụ python-dev (+ db sau này)
├── requirements.txt                 # thư viện — thêm dần theo tuần (≈ go.mod)
├── .env / .env.example              # API key (từ tuần 3)
└── practice/
    ├── day01/                       # đề bài hôm nay
    └── day01-solution/              # đáp án — KHÔNG mở trước khi tự làm
```

## Cách bắt đầu

### Đường 1 — VS Code Dev Containers (KHUYÊN DỤNG)

Trên Windows chỉ cần: **Docker Desktop đang chạy** + **VS Code** + extension
**Dev Containers** (`ms-vscode-remote.remote-containers`). Không cài Python.

1. VS Code → mở thư mục `C:\learning\python`
2. Thông báo góc dưới phải "Reopen in Container" → nhấn (hoặc `F1` → gõ "Reopen in Container")
   — lần đầu mất vài phút để tải image
3. Mở terminal trong VS Code (`` Ctrl+` ``) → bạn đang ở trong Linux, có Python sẵn
4. Kiểm tra:

```bash
python --version     # Python 3.13.x
python practice/day01/main.py
```

### Đường 2 — Docker Compose (không cần VS Code)

Chạy từ thư mục `C:\learning\python` (hoặc thêm `-f C:\learning\python\docker-compose.yml`):

```powershell
docker compose build                              # build image lần đầu
docker compose run --rm python-dev                # vào shell trong container
docker compose run --rm python-dev python practice/day01/main.py
docker compose down                               # dọn dẹp
```

## Quy ước học

1. Tự làm bài trong `practice/dayXX/` **trước**, chỉ đối chiếu solution khi xong hoặc stuck > 30 phút
2. Thư viện mới chỉ thêm vào `requirements.txt` khi đúng tuần roadmap nói đến
3. Từ tuần 2: mỗi project đều lên GitHub; từ tuần 4: ít nhất 1 project deploy có URL public
