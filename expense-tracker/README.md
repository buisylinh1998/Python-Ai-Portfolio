# Expense Tracker API — Python Learning Project

Project xuyên suốt theo `../Yêu-cầu-dự-án.md`: **API quản lý chi tiêu cá nhân + AI**.
**Đã hoàn thành đủ 6 cấp độ.**

| Level | Nội dung | Trạng thái |
|---|---|---|
| 1–2 | Python nền tảng, OOP, kiến trúc 3 tầng (bản CLI, đã được thay thế) | ✅ |
| 3 | REST API FastAPI + Pydantic + Swagger | ✅ |
| 4 | MySQL + SQLAlchemy + Repository + phân trang/lọc/sắp xếp | ✅ |
| 5 | Auth: bcrypt + JWT + CORS + Authorization theo user + Background tasks | ✅ |
| 6 | AI: LLM hỏi đáp (fallback offline), tìm kiếm embeddings, dự đoán chi tiêu | ✅ |

## Chạy

```powershell
# (đứng tại C:\learning\python)
docker compose up -d                    # chạy MySQL + sẵn sàng API
docker compose run --rm python-dev      # vào container
cd expense-tracker
python main.py                          # API → http://localhost:8000
```

- **Swagger UI:** http://localhost:8000/docs — nút **Authorize** (góc phải) → đăng nhập
  bằng username/password → toàn bộ endpoint có ổ khoá mở, bấm thử được luôn
- **Test:** `python -m pytest -v` (chạy trên sqlite tạm, không cần MySQL đang bật)

## Endpoints

| Method | Endpoint | Chức năng |
|---|---|---|
| GET | `/health` | server sống |
| POST | `/auth/register` / `/auth/login` | đăng ký / đăng nhập → JWT |
| GET | `/auth/me` | thông tin user hiện tại (cần token) |
| GET/POST | `/categories` | danh sách / thêm danh mục |
| GET/POST | `/expenses` | danh sách (lọc `category`, `min_amount`, `date_from`...; sắp `sort_by`+`order`; phân trang `limit`+`offset`) / tạo |
| GET/POST/PUT | `/budgets`, `/budgets/status?month=` | đặt ngân sách tháng / sửa / so với chi thực tế (spent, remaining, percent) |
| GET | `/expenses/stats` | thống kê tổng + theo danh mục (`?month=2026-12`) |
| GET | `/expenses/monthly` | chuỗi tổng chi theo tháng |
| GET/PUT/PATCH/DELETE | `/expenses/{id}` | chi tiết / sửa / xoá |
| POST | `/ai/ask` | hỏi đáp chi tiêu — LLM diễn giải số liệu DB (không có key → fallback cục bộ) |
| POST | `/ai/search` | tìm khoản chi theo Ý nghĩa (embeddings + cosine; fallback từ khoá) |
| GET | `/ai/forecast` | dự đoán chi tiêu tháng tới (trung bình động pandas/numpy) |

Mọi endpoint trừ `/health` + `/auth/*` đều cần `Authorization: Bearer <token>`,
và **mỗi user chỉ thấy dữ liệu của chính mình** (Authorization ở tầng repository).

## Kiến trúc (mục tiêu Level 4 trong tài liệu — đã đạt)

```
main.py (chạy uvicorn)
   └─ expense_tracker/
        api/           mặt tiền HTTP: auth, expense, category, ai + deps (JWT gác cổng)
        services/      nghiệp vụ:   auth, category, expense, ai
        repositories/  truy vấn DB: user, category, expense (mọi query lọc user_id)
        models/        bảng MySQL:  User, Category, Expense (SQLAlchemy ORM)
        schemas/       JSON vào/ra: Pydantic
        core/          config (env), database (engine/session), security (bcrypt+JWT)
```

Luồng 1 request: `HTTP → api → service → repository → MySQL` (và ngược lại).
Chi tiết từng tầng + luồng: xem [FLOW.md](FLOW.md).

## AI (Level 6) — không cần API key vẫn chạy

Nguyên tắc: **số liệu tính từ database, LLM chỉ diễn giải — không bịa số.**

- `LLM_API_KEY` để trống → mọi tính năng AI dùng **fallback cục bộ** (khuôn mẫu
  câu đúng số liệu / tìm từ khoá) — app chạy hoàn chỉnh, hợp cho học + demo
- Điền key vào `.env` → tự chuyển sang LLM thật (OpenAI/OpenRouter/Gemini —
  mọi nhà cung cấp tương thích OpenAI đều dùng được qua `LLM_BASE_URL`)
- Embeddings dùng `text-embedding-3-small`; quy mô nhỏ so cosine bằng numpy
  trong bộ nhớ — khi dữ liệu lớn chuyển Chroma/pgvector (đã comment sẵn trong compose)
