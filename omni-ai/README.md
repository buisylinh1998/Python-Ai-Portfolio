# 🤖 OmniAI — Nền tảng Trợ lý AI đa năng + AI Agent

> Modular Monolith · FastAPI · PostgreSQL · Qdrant · Redis · LangGraph (G7) · Multi-LLM (Gemini/OpenAI)
> Triển khai theo roadmap 10 giai đoạn trong `../Dự-án-OmniAI.md`.

## Tiến độ

| Giai đoạn | Nội dung | Trạng thái |
|---|---|---|
| **G1** | Foundation: compose (PG/Qdrant/Redis) · FastAPI · **Alembic** · JWT + **RBAC** · core | ✅ |
| **G2** | Chat Engine · Provider Interface (OpenAI/Gemini/Mock) · SSE · Token tracking | ✅ |
| **G3** | Intent Detection · Tool Registry/Executor · Permission Gate · Human Approval | ✅ |
| **G4** | Web Research (Tavily · Crawler · citation nguồn + ngày) | ✅ |
| **G5** | RAG + Document AI (PDF/DOCX/Excel · OCR deferr) | ✅ |
| **G6** | Data Analysis (Pandas sandbox whitelist ops · Plotly) | ✅ |
| **G7** | AI Agent **LangGraph** (plan→act→observe→reflect · retry · streaming events · approval pause) | ✅ |
| **G8** | Memory: preferences + facts (PG) · chat tự nhận context mỗi lượt | ✅ |
| **G9** | Audit log DB · Agent Evaluation 10/10 · Langfuse hook · CI · endpoint audit admin | ✅ |
| **G10** | React/TS/Tailwind frontend (chat streaming · agent events · RAG citation · chart Plotly · memory) · nginx deploy | ✅ (build frontend cần Node — xem Giới hạn) |

## 🚀 Chạy

```bash
cd omni-ai
cp .env.example .env && nano .env       # điền key (Gemini/OpenAI · Tavily · Langfuse tuỳ)
docker compose up -d postgres redis qdrant
docker compose build app frontend

docker compose run --rm app alembic upgrade head     # schema qua Alembic
docker compose run --rm app python seed.py           # user admin demo
docker compose up -d app frontend                    # API :8000 + UI :5173
```

| Sau khi chạy | URL |
|---|---|
| 💬 **Chat UI (React)** | http://localhost:5173 |
| 📖 Swagger | http://localhost:8000/docs |
| 🗄 phpMyAdmin-kiểu (psql) | `docker compose exec postgres psql -U omni -d omniai` |

Dev mode (sửa code không restart): thay 2 dòng cuối bằng
`docker compose run --service-ports --rm app bash -c "python main.py"`
— hoặc frontend dev: `cd frontend && npm install && npm run dev` (proxy CORS đã mở 5173).

## 🧪 Kiểm thử

```bash
# Unit/Integration — sqlite trong bộ nhớ, không cần PG/Redis đang bật
docker compose run --rm app bash -c "pip install -q pytest && python -m pytest -v"

# Kiểm thử tích hợp PostgreSQL thật (alembic + API cùng PG)
docker compose run --rm app bash -c "alembic upgrade head && python -m pytest -v"
```

## 🗃 Migrations (Alembic)

```bash
docker compose run --rm app alembic upgrade head            # áp dụng mọi migration
docker compose run --rm app alembic revision --autogenerate -m "mô tả"   # sinh migration mới sau khi đổi model
docker compose run --rm app alembic downgrade -1            # lùi 1 bước
```

Quy tắc: đổi model trong code → luôn kèm migration mới. Không bao giờ DROP bảng có dữ liệu.

## 🏗 Kiến trúc (Modular Monolith)

```
omni-ai/
├── omni_ai/
│   ├── core/          # config(env) · database(PG) · cache(Redis) · exceptions · security(JWT)
│   ├── security/      # deps RBAC (get_current_user/admin) · guardrails (injection/PII/untrusted)
│   ├── auth/          # G1: models · repo · service · router (register/login/me/admin)
│   ├── llm/           # G2: Provider interface + adapters (OpenAI/Gemini) + factory
│   ├── chat/          # G2: sessions · SSE streaming
│   ├── intent/        # G3: intent router
│   ├── tools/         # G3: registry + executor + permission gate
│   ├── agent/         # G7: LangGraph orchestrator
│   ├── web_research/  # G4: Tavily + crawler + citation
│   ├── rag/           # G5: ingest + retrieval + rerank (Qdrant)
│   ├── documents/     # G5: parsers PDF/DOCX/Excel/OCR
│   ├── data_analysis/ # G6: Pandas sandbox + charts
│   ├── memory/        # G8: lịch sử + preferences
│   ├── reports/       # G6+: exporters
│   ├── integrations/  # G3+: REST bên thứ ba
│   ├── observability/ # G9: Langfuse hooks
│   └── api/           # routers gom (khi số router tăng)
├── alembic/           # migrations (0001: users)
├── tests/             # pytest — sqlite in-memory, không cần PG đang bật
├── evals/             # (G9) agent evaluation
├── frontend/          # (G10) React
└── docker-compose.yml # postgres · redis · qdrant · app
```

Quy ước module: `router.py` mỏng → `service.py` nghiệp vụ → `repo.py` query → `schemas.py` JSON. Module sở hữu model của mình (modular ownership).

## ⚠️ Giới hạn đã biết (trung thực — theo mục "kết quả cuối cùng" của prompt)

1. **Frontend build**: source React/Vite/Tailwind chuẩn đầy đủ nhưng môi trường học không có Node/npm → chưa verify build. Chạy: `cd frontend && npm install && npm run dev`
2. **OCR (PaddleOCR)**: defer — upload ảnh trả lỗi hướng dẫn rõ ràng (không âm thầm rỗng)
3. **DataFrame sandbox in-memory**: restart mất frame (metadata vẫn ở PG) — production: DuckDB/PG staging
4. **Approval phiếu + rate limit in-memory**: restart mất — production: lưu PostgreSQL/Redis
5. **Playwright**: trang cần render JS chưa crawl được (crawler đủ cho trang tĩnh)
6. **OpenTelemetry**: chưa wire (Langfuse đã phủ agent trace) — hướng phát triển
7. **MCP server**: tools expose qua REST + registry — MCP protocol là nâng cấp tiếp theo
8. **Token usage trong SSE stream**: provider không trả usage khi stream — track đầy đủ ở endpoint non-stream
9. **Rerank/semantic RAG cần API key thật** (Qdrant + embed model) — không key: keyword fallback trung thực
