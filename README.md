# 🛍️ AI Shop — E-commerce Backend + AI Business Assistant

![CI](https://github.com/YOUR_USERNAME/YOUR_REPO/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.1xx-009688?logo=fastapi&logoColor=white)
![Tests](https://img.shields.io/badge/Tests-27%20passed-brightgreen)
![License](https://img.shields.io/badge/License-MIT-yellow)

> **Trợ lý AI trả lời câu hỏi về hoạt động kinh doanh** — "Sản phẩm nào bán chạy nhất?",
> "Kho nào đang sắp hết hàng?", "Doanh thu tháng này thế nào?", "Chính sách hoàn tiền?"
> — AI **tự chọn tool** query MySQL/Qdrant rồi trả lời **kèm nguồn dữ liệu**, không bịa số.

**Chat demo có sẵn:** chạy project rồi mở `http://localhost:8000/` — không cần đăng nhập.

---

## ✨ Tính năng

### Backend (Python · FastAPI · MySQL · SQLAlchemy · Redis)
| Tính năng | Điểm kỹ thuật |
|---|---|
| 🔐 Auth JWT | Đăng ký/đăng nhập, bcrypt hash, endpoint gác cổng bằng `Depends` |
| 📦 Products CRUD | Lọc (category/giá/tồn kho) · tìm kiếm · sắp xếp · **phân trang** |
| ⚡ Redis cache | Cache-aside cho product detail + stats (TTL + invalidate khi ghi) |
| 🧾 Orders | **Transaction thật**: tạo đơn + items + trừ kho trong 1 commit — mua vượt kho → rollback, kho không mất hàng. Giá do **server** tính từ DB (chống client tự định giá) |
| 📊 Stats | Doanh thu theo tháng · top bán chạy · low-stock — cache 60s |
| 📄 Documents | Nguồn dữ liệu cho RAG: lưu MySQL + index vector Qdrant |
| 🛡 Rate limit | Endpoint public giới hạn 15 req/phút/IP (bảo vệ quota LLM) |
| 📋 Audit log | Ghi vết đơn hàng bằng FastAPI BackgroundTasks |

### AI (Gemini · OpenAI-compatible · Qdrant)
| Tính năng | Điểm kỹ thuật |
|---|---|
| 🤖 **Agent tool-calling** | Vòng lặp `model → tool → model` (tối đa 4 bước) với 4 tool: sales stats / low stock / tìm sản phẩm / tìm tài liệu. `tool_trace` + `sources` trả về cùng answer — minh bạch nguồn |
| 📚 **RAG** | Pipeline: chunk (~500 ký tự) → embed → **Qdrant** → retrieval có **citation** `[tài liệu: tiêu đề]` |
| ⌨️ **Streaming SSE** | Trả lời chạy ra từng miếng (`data: {"delta": ...}` → `[DONE]`) |
| 💬 **Chat UI** | Trang web chat tại `/` — thuần HTML/JS, không framework |
| 🆓 **Fallback mode** | Không có `LLM_API_KEY`? Mọi tính năng AI vẫn chạy ở chế độ cục bộ (đúng số liệu từ DB) — demo được không cần tiền |

**Nguyên tắc số 1 của phần AI:** số liệu **luôn tính từ MySQL/Qdrant** — LLM chỉ được
chọn tool và diễn giải. System prompt nhắc luật này → chống hallucination có chủ đích.

---

## 🏗 Kiến trúc

```
                        ┌──────────── AI LAYER ────────────┐
Chat UI (/) ──┐         │  Agent (tool-calling loop)       │──▶ LLM API (Gemini/OpenAI…)
Postman ──────┼──▶ api/ │  RAG (chunk→embed→retrieve)      │──▶ Qdrant (vector DB)
              │         │  Streaming (SSE)                 │──▶ Redis (cache, rate limit)
              │         └──────────────────────────────────┘
              │                    │  số liệu
              │                    ▼
              │         services/  (nghiệp vụ, luật chơi)
              │                    │
              │         repositories/  (mọi câu query)
              │                    │
              │         models/  (bảng MySQL: User, Category, Product, Order, Document)
              │                    │
              └────────────▶ 🐳 MySQL (docker)   ◀── phpMyAdmin
```

Phân tầng 6 lớp (mỗi file một vai):

```
ai-shop/
├── main.py                  # điểm vào: python main.py → uvicorn :8000
├── seed.py                  # dữ liệu demo: 8 sản phẩm, 12 đơn/3 tháng, 2 tài liệu
├── ai_shop/
│   ├── api/                 # mặt tiền HTTP: auth · products · orders · stats · documents · ai · public_ai
│   ├── services/            # nghiệp vụ: auth · product(cache) · order(transaction)
│   │                        #   stats(cache) · document(RAG) · tools · agent(bộ não)
│   ├── repositories/        # mọi query DB — order_repository là bài Transaction
│   ├── models/              # bảng MySQL (SQLAlchemy ORM)
│   ├── schemas/             # hợp đồng JSON vào/ra (Pydantic)
│   ├── core/                # config(env) · database · security(JWT) · cache(Redis)
│   │                        #   · llm(chat/embed/stream) · vector(Qdrant)
│   ├── static/chat.html     # giao diện chatbot
│   └── exceptions.py        # lỗi nghiệp vụ → HTTP status ở main.py
└── tests/                   # 27 test — KHÔNG cần MySQL/Redis/Qdrant đang chạy
```

---

## 🚀 Chạy dự án

```powershell
# 1. Bật hạ tầng (MySQL + Redis; Qdrant bật khi cần RAG semantic)
docker compose up -d mysql redis

# 2. Chạy app trong container (lần đầu chạy seed để có dữ liệu demo)
docker compose run --service-ports --rm python-dev bash -c "cd ai-shop && python seed.py && python main.py"
```

| Sau khi chạy | URL |
|---|---|
| 💬 **Chat UI** | http://localhost:8000/ |
| 📖 Swagger UI | http://localhost:8000/docs |
| 🗄 phpMyAdmin | http://localhost:8000 → xem `../docker-compose.yml` (cổng 80) |

**Tài khoản demo:** `admin@example.com` / `password123`

### Cấu hình `.env` (copy từ `.env.example` ở repo root)

```ini
LLM_API_KEY=<key Gemini từ aistudio.google.com hoặc OpenAI>
LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai
LLM_MODEL=gemini-3.5-flash-lite
LLM_EMBED_MODEL=text-embedding-004
JWT_SECRET=<chuỗi ngẫu nhiên>
```

> **Không có key?** Vẫn chạy được 100% — AI trả lời bằng chế độ fallback (khuôn mẫu
> câu + tìm từ khoá, số liệu vẫn thật từ database). `debug` trong response cho biết
> đang chạy nhánh `"llm"` hay `"fallback"`.

---

## 🧪 Kiểm thử

```powershell
# chạy toàn bộ (dùng SQLite tạm — không cần MySQL/Redis/Qdrant đang bật)
docker compose run --rm python-dev bash -c "cd ai-shop && python -m pytest -v"
```

**27 test** phủ:

| Nhóm | Kiểm chứng |
|---|---|
| Auth (4) | register/login/JWT sai-hết-hạn → 401 |
| Products (6) | CRUD · lọc/tìm/phân trang · **cache miss→hit→invalidate** |
| Orders (5) | **transaction trừ kho** · mua vượt kho → 400 & kho nguyên vẹn · isolation giữa user |
| AI fallback (6) | routing đúng tool cho đúng câu hỏi · **số liệu trong answer khớp DB** · nhánh LLM qua mock |
| RAG (3) | ingest → retrieval · citation · không khớp → rỗng (không bịa) |
| Public bot (3) | không cần JWT · **rate limit 429** · chat UI được serve |

**CI/CD:** GitHub Actions (`.github/workflows/ci.yml`) tự chạy test mỗi `push`/`pull_request` —
badge CI đầu trang chính là trạng thái thật.

---

## 📡 API Endpoints

| Method | Endpoint | Chức năng |
|---|---|---|
| GET | `/health` | trạng thái server |
| POST | `/auth/register` · `/auth/login` | JWT |
| GET | `/auth/me` | user hiện tại 🔒 |
| GET/POST/PATCH/DELETE | `/products` · `/products/{id}` | CRUD + lọc/tìm/sắp/phân trang 🔒 |
| GET | `/products/low-stock` | tồn kho ≤ threshold 🔒 |
| POST | `/orders` | đặt hàng — **transaction** trừ kho 🔒 |
| GET | `/orders` · `/orders/{id}` | đơn của tôi 🔒 |
| GET | `/stats/revenue` · `/top-products` · `/low-stock` · `/summary` | thống kê (cache 60s) 🔒 |
| GET/POST | `/documents` | danh sách / **RAG ingest** 🔒 |
| POST | `/ai/ask` | 🤖 Agent tool-calling 🔒 |
| POST | `/ai/chat/stream` | ⌨️ Streaming SSE 🔒 |
| POST | `/ai/search-docs` | 📚 RAG retrieval 🔒 |
| POST | `/ai/public/ask` · `/ai/public/chat/stream` | 🌍 bản public (rate limit, không JWT) |
| GET | `/` | 💬 chat UI |

🔒 = cần `Authorization: Bearer <token>` — import `postman_collection.json` vào Postman
để test trọn bộ (token tự lưu sau request Login).

---

## 🔍 Bốn luồng đáng đọc nhất (theo thứ tự)

1. **Transaction đặt hàng** — `repositories/order_repository.py`: flush → trừ stock →
   commit tất-cả-hoặc-không-cái-gì; test chứng minh mua vượt kho không mất hàng
2. **Cache-aside Redis** — `core/cache.py` + `services/product_service.py`:
   miss → query DB → set TTL; ghi → invalidate; Redis chết → API không chết
3. **Agent loop** — `services/agent_service.py`: gửi messages + TOOL_SCHEMAS cho LLM,
   thực thi `tool_calls` bằng dữ liệu thật, vòng tối đa 4 bước; log trace từng bước
4. **RAG pipeline** — `services/document_service.py` + `core/vector.py`:
   chunk → embed → Qdrant upsert → semantic retrieval có citation + keyword fallback

---

## 🗺 Hướng phát triển

- [ ] **LangGraph** — nâng vòng lặp agent hiện tại (tự viết) sang StateGraph khi luồng quyết định phức tạp
- [ ] **Alembic migration** — thay `create_all` khi schema đổi trên dữ liệu thật
- [ ] **Message queue** (RabbitMQ/Kafka) — tách audit/email sang consumer
- [ ] **Deploy** Render/Railway + HTTPS — chỉ đổi env, không sửa code (config đã tách khỏi source)
- [ ] **Agent evaluation** — bộ câu hỏi + đáp án mong đợi, đo độ chính xác chọn tool

---

*Project tổng hợp lộ trình 8 tuần Python → AI Engineer: Python core → FastAPI →
Database/Redis → Testing/Docker/CI → LLM → RAG → Agent → Portfolio. Xem `../Lộ-trình.md`.*
