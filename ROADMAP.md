# PYTHON ĐỂ LÀM AI ENGINEER — LỘ TRÌNH 30 NGÀY

> **Mục tiêu:** đủ kỹ năng + portfolio để bắt đầu nộp CV vị trí **AI Engineer (LLM Apps)** sau 30 ngày.
> **Giả định:** ~4 giờ/ngày, học song song với Go (nhánh này chỉ lo Python).
> **Nói thẳng:** 30 ngày đưa bạn tới mức "junior-ready portfolio". Vòng phỏng vấn + offer có thể kéo thêm 2–6 tuần sau đó — đó là bình thường, không phải thất bại.

---

## Nguyên tắc học (giống hệt cách bạn đang học Go)

1. Mỗi ngày: đọc `HUONG-DAN.md` → **tự làm** bài trong `practice/dayXX/` → đối chiếu `dayXX-solution/`.
2. KHÔNG mở solution trước khi tự viết. Stuck quá 30 phút thì xem gợi ý, không copy nguyên khối.
3. Mỗi project phải lên GitHub. **Deploy > hoàn hảo** — link demo chạy được giá trị hơn code đẹp mà không chạy.
4. Cuối mỗi tuần: tự trả lời được "tuần này tôi làm được cái gì mình chưa làm được trước đây?"

## Cấu trúc thư mục

```
python-learning/
├── ROADMAP.md            ← file này
└── practice/
    ├── day01/            ← bài của bạn
    │   ├── HUONG-DAN.md  ← hướng dẫn + đề bài
    │   └── main.py
    ├── day01-solution/   ← đáp án để đối chiếu (không mở sớm!)
    └── ...
```

---

## TUẦN 1 — Python nền tảng (Ngày 1–7)

Vì bạn đã biết Go nên đi rất nhanh: mỗi khái niệm đều có "bản dịch" từ Go.

| Ngày | Chủ đề | Nội dung |
|---|---|---|
| 1 | Setup + cú pháp đầu tiên | Cài Python, venv/uv, pip; biến, kiểu dữ liệu, f-string, input từ bàn phím |
| 2 | Luồng điều khiển + collection | `if/elif/match`, `for/while`, `range`; list/tuple/dict/set, slicing, unpacking |
| 3 | Functions + modules | `def`, default params, `*args/**kwargs`, type hints, `import`, `if __name__ == "__main__"` |
| 4 | OOP | `class`, `__init__`, method, `@dataclass`, magic methods, kế thừa, property |
| 5 | Exceptions + file + JSON | `try/except/finally`, `raise`, custom exception, `pathlib`, đọc/ghi JSON + CSV |
| 6 | Idioms Python | list/dict comprehension, decorator, generator, context manager (`with`) |
| 7 | pytest + mini-project | `pytest`, assert, fixture cơ bản → **Mini-project 1: CLI app** (todo hoặc chi tiêu) lưu JSON + có test |

**Điểm chốt tuần 1:** viết Python thoải mái ở mức script/console, không còn tra cú pháp mỗi dòng.

## TUẦN 2 — Backend FastAPI (Ngày 8–14) — "dịch" project shop của bạn sang Python

Bạn đã làm hết những việc này bằng Gin + GORM rồi, nên chỉ là đổi ngôn ngữ:

| Ngày | Chủ đề | Ánh xạ từ Go |
|---|---|---|
| 8 | FastAPI đầu tiên | Route, path/query params, Pydantic (≈ DTO + validation), uvicorn, Swagger tự sinh |
| 9 | CRUD + Database | SQLAlchemy (≈ GORM), SQLite/PostgreSQL, Alembic migration cơ bản |
| 10 | Auth | JWT, hash password (bcrypt), dependency injection (≈ middleware/context) |
| 11 | Middleware + error handling | CORS, custom exceptions → HTTP errors, response model chuẩn |
| 12 | Test API | `pytest` + `httpx.TestClient`, cấu trúc project theo layer như Go |
| 13–14 | **Project 1: Shop API** | Viết lại shop (users/auth/products/orders) bằng FastAPI + PostgreSQL, push GitHub |

**Điểm chốt tuần 2:** có project 1 trên GitHub — chứng minh bạn là backend Python, không phải người "mới học Python".

## TUẦN 3 — LLM + RAG (Ngày 15–21) — phần "AI" thật sự

| Ngày | Chủ đề | Nội dung |
|---|---|---|
| 15 | Gọi LLM API | SDK OpenAI/Anthropic (hoặc free: Gemini/OpenRouter), streaming, token + chi phí, giữ API key trong env var |
| 16 | Prompt + structured output | System/user prompt, few-shot, JSON output có schema (Pydantic), xử lý retry + lỗi |
| 17 | Tool use / function calling | Cho model "gọi hàm" của bạn — xây chatbot CLI có vài tool |
| 18 | Embeddings + vector DB | Embedding là gì, Chroma/pgvector, index + similarity search, chunking |
| 19 | RAG pipeline | Load tài liệu (PDF/MD) → chunk → embed → retrieve → generate **có citation nguồn** |
| 20 | RAG hoàn chỉnh + evals | RAG chatbot có API endpoint; đo chất lượng đơn giản (bộ câu hỏi + đáp án mong đợi) |
| 21 | **Project 2: RAG chatbot** | Hoàn thiện, README rõ, push GitHub |

**Điểm chốt tuần 3:** giải thích được bằng lời: embedding, chunking, retrieval, token, hallucination và cách RAG giảm nó.

## TUẦN 4 — Agents + Deploy + Portfolio + Interview (Ngày 22–30)

| Ngày | Chủ đề | Nội dung |
|---|---|---|
| 22 | Agent từ số 0 | Tự viết vòng lặp model → tool → model **không framework** (hiểu căn bản là ở đây) |
| 23 | Agent nhiều tool + guardrails | Giới hạn vòng lặp, xử lý tool lỗi, giới thiệu MCP |
| 24 | Framework agent | LangGraph/LangChain ở mức dùng được — và hiểu nó làm gì giúp mình |
| 25 | Evals + cost tracking | Bộ test chất lượng, log, đếm token/chi phí |
| 26 | **Deploy** | Docker hoá (bạn đã biết từ Go!) + deploy Render/Railway/HF Spaces → **URL public** |
| 27 | **Project 3 + Portfolio** | Hoàn thiện project, README mỗi repo: vấn đề → giải pháp → demo link/GIF |
| 28 | CV + lý thuyết phỏng vấn | CV 1 trang (GitHub + demo link); ôn: GIL, mutable vs immutable, list vs tuple, decorator, RAG flow, token, hallucination |
| 29 | Mock interview | Tự trình bày từng project 5 phút; luyện Python/SQL cơ bản trên LeetCode easy |
| 30 | Apply | Nộp 20–30 đơn đầu tiên (TopCV/LinkedIn/ITviec) + lập danh sách điểm cần deepen vòng 2 |

---

## Checklist "đủ điều kiện xin việc" — in ra, dán lên tường

- [ ] Python thành thạo cú pháp + idioms, code có type hints
- [ ] Tự xây được REST API FastAPI hoàn chỉnh: CRUD + JWT + DB + tests
- [ ] Tự xây được RAG pipeline (không chỉ gọi thư viện làm hộ)
- [ ] Tự viết được agent loop đơn giản từ số 0
- [ ] **3 project trên GitHub:** Shop API (FastAPI) · RAG chatbot · Agent — tối thiểu 1 cái **deployed có URL**
- [ ] Giải thích được: embedding, chunking, RAG flow, token/cost, hallucination, GIL, mutable vs immutable
- [ ] CV 1 trang có link GitHub + demo

Đủ checklist này = bạn cạnh tranh được ở mức junior AI Engineer, và **vị thế "backend + AI" của bạn mạnh hơn "thuần AI"**.

## Chi phí & công cụ cần chuẩn bị

- **Python 3.12+**, VS Code + extension Python/Pylance
- **API key LLM:** có đường miễn phí (Google Gemini free tier, OpenRouter free models) hoặc OpenAI/Anthropic — dùng để học ~$5–10 là quá đủ. Chỉ cần từ ngày 15 trở đi.
- **Deploy miễn phí:** Render / Railway free tier, Hugging Face Spaces
