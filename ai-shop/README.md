# AI Shop — E-commerce Backend + AI Business Assistant

Project tổng hợp lộ trình 8 tuần (`../Lộ-trình.md`) — kết hợp **Nhóm A-E kỹ năng**:
Python backend vững (A) · FastAPI architecture (B) · Production (C) · AI Engineering (D).

> **Câu chuyện project** (đúng theo `../Project-AI-E-commerce.md`):
> AI trả lời câu hỏi về hoạt động kinh doanh — "Sản phẩm nào bán chạy nhất?",
> "Kho nào sắp hết hàng?", "Doanh thu tháng này thế nào?", "Tài liệu hoàn tiền đâu?"
> — bằng cách **tự chọn tool** để query MySQL / RAG, rồi trả lời **kèm nguồn**.

## ✅ Đã hiện thực

| Tuần | Nội dung | Ở đâu trong project |
|---|---|---|
| 1-2 | Python + FastAPI + Pydantic + DI | `api/`, `schemas/`, `services/` |
| 3 | SQLAlchemy + MySQL + Transaction + JWT + **Redis cache** | `models/`, `repositories/order_repository.py` (transaction trừ kho), `core/cache.py` |
| 4 | Pytest + Docker + CI + Background tasks | `tests/` (24 test), `docker-compose.yml`, `../.github/workflows/ci.yml`, audit log |
| 5 | LLM API + **Streaming SSE** + error handling | `core/llm.py`, `api/ai.py` (`/ai/chat/stream`) |
| 6 | RAG: chunk → embed → **Qdrant** → retrieval có citation | `services/document_service.py`, `core/vector.py` |
| 7 | Agent **tool-calling loop** (≈ LangGraph viết tay) | `services/agent_service.py`, `services/tools.py` |

**Nguyên tắc xuyên suốt:** số liệu LUÔN từ MySQL/Qdrant — LLM chỉ chọn tool + diễn giải,
không bao giờ bịa số. Không có `LLM_API_KEY` → mọi tính năng AI chạy **fallback cục bộ**.

## 🏃 Chạy

```powershell
# (đứng tại C:\learning\python)
docker compose up -d mysql redis phpmyadmin     # hạ tầng (qdrant tự bật khi cần key)
docker compose run --service-ports --rm python-dev bash -c "cd ai-shop && python seed.py && python main.py"
```

- Swagger: `http://localhost:8000/docs` — login `admin@example.com` / `password123`
- 24 test: `python -m pytest -v` (sqlite tạm, không cần MySQL/Redis/Qdrant)
- CI tự chạy test mỗi push (GitHub Actions — `.github/workflows/ci.yml` ở repo root)

## 🧭 Bốn luồng cốt lõi (đọc code theo đúng thứ tự này)

### 1. Đặt hàng — TRANSACTION (tuần 3) — `api/orders.py → order_service → order_repository`
```
POST /orders {items: [{product_id, quantity}]}
→ service kiểm tra TỪNG sản phẩm: tồn tại? đủ hàng? (không đủ → 400, chưa đụng DB ghi)
   + GIÁ lấy từ DB (client chỉ gửi id+quantity — chống tự định giá!)
→ repo.create_order(): tạo orders + order_items + TRỪ stock — MỘT commit
   lỗi giữa đường → rollback() → DB nguyên vẹn (không có 'đơn ảo, kho mất')
→ xoá cache thống kê (doanh thu vừa đổi) → BackgroundTasks ghi audit log
```

### 2. Cache Redis — CACHE-ASIDE (tuần 3) — `core/cache.py + product_service`
```
GET /products/1 → cache get_json("shop:product:1")
   ├─ HIT  → trả ngay (_cache: hit) — 0 query MySQL
   └─ MISS → query MySQL → set_json(ttl 5 phút) → trả (_cache: miss)
PATCH /products/1 → ghi DB → delete_prefix("shop:product:")  ← QUAN TRỌNG nhất
Redis chết → nuốt lỗi, coi như miss — API KHÔNG BAO GIỜ chết vì cache
Thử trong Postman: gọi detail 2 lần liền, nhìn cờ _cache đổi miss→hit
```

### 3. RAG — tài liệu nội bộ (tuần 6) — `document_service + core/vector.py (Qdrant)`
```
INGEST (POST /documents): content → CHUNK (~500 ký tự) → EMBED (LLM API)
                          → Qdrant upsert (vector + payload{title, text})
QUERY  (POST /ai/search-docs): câu hỏi → embed → Qdrant top_k
                          → các đoạn GẦN NGHĨA NHẤT + score + title (citation)
Không key → fallback: quét từ khoá LIKE trong MySQL (logic OR + điểm số)
MySQL giữ bản GỐC; Qdrant chỉ là CHỈ MỤC tìm kiếm ngữ nghĩa
```

### 4. AGENT — bộ não (tuần 7) — `agent_service + tools.py`
```
POST /ai/ask {"question": "Sản phẩm nào bán chạy nhất?"}
1. Nhận yêu cầu            ← api/ai.py
2. Phân tích               ← LLM đọc câu hỏi (hoặc fallback đo từ khoá, bỏ dấu)
3. Chọn tool               ← function calling: get_sales_stats / get_low_stock /
                             search_products / search_docs
4. Query DB / RAG          ← TOOL_RUNNERS thực thi bằng dữ liệu THẬT
5. Tổng hợp                ← kết quả tool gửi lại LLM → câu trả lời
6. Trả lời kèm nguồn       ← tool_trace + sources[] (mysql/qdrant + ref)
Vòng lặp tối đa MAX_STEPS=4; không key → chạy đúng 1 tool + dựng câu từ số liệu
```

## 📡 Endpoints

| Method | Endpoint | Ghi chú |
|---|---|---|
| POST | `/auth/register`, `/auth/login` · GET `/auth/me` | JWT |
| GET/POST/PATCH/DELETE | `/products`, `/products/{id}` | detail có cache; lọc category/keyword/giá + phân trang |
| GET | `/products/low-stock` | tồn kho ≤ threshold |
| POST | `/orders` | **transaction** đơn+items+trừ kho |
| GET | `/orders`, `/orders/{id}` | đơn của tôi (isolation theo user) |
| GET | `/stats/revenue`, `/top-products`, `/low-stock`, `/summary` | **Redis cache 60s** |
| GET/POST | `/documents` | POST = RAG ingest (chunk+embed+index) |
| POST | `/ai/ask` | **Agent** tool-calling |
| POST | `/ai/chat/stream` | **Streaming SSE** |
| POST | `/ai/search-docs` | **RAG** retrieval |

## 🗂 Cấu trúc

```
ai-shop/
├── main.py                    điểm vào (uvicorn)
├── seed.py                    dữ liệu demo: 8 sản phẩm, 12 đơn/3 tháng, 2 tài liệu
├── ai_shop/
│   ├── core/                  config · database · security(JWT) · cache(Redis)
│   │                          · llm(chat/embed/stream) · vector(Qdrant)
│   ├── models/                User · Category · Product · Order/OrderItem · Document
│   ├── repositories/          mọi query DB (order_repository = bài Transaction)
│   ├── services/              auth · product(cache) · order(transaction) · stats(cache)
│   │                          · document(RAG) · tools(4 tay chân) · agent(bộ não)
│   ├── schemas/               hợp đồng JSON (Pydantic)
│   └── api/                   routers: auth · products · orders · stats · documents · ai
└── tests/                     24 test — KHÔNG cần MySQL/Redis/Qdrant đang chạy
```

## 🚀 Bước tiếp theo (ghi rõ trong lộ trình tuần 7-8)

- **LangGraph**: vòng lặp agent hiện tại chính là node+edge của LangGraph viết tay —
  nâng cấp = thay vòng `for` bằng StateGraph khi agent cần nhiều nhánh quyết định
- **Message Queue** (Kafka/RabbitMQ): chuyển ghi audit + gửi email thành consumer riêng
- **Alembic migration**: thay `create_all` khi schema đổi trên dữ liệu thật
- **Deploy**: Render/Railway + đổi `DATABASE_URL` — không phải sửa code (lợi ích của config qua env)
