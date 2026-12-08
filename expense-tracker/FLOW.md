# FLOW — Luồng chạy chi tiết của Expense Tracker

> Project mẫu tuần 1: **một project Python chuẩn gồm những gì, file nào nắm file nào,
> luồng chạy đi và về thế nào.** Đọc xong file này, mở code ra đối chiếu từng bước.

---

## 1. Cấu trúc project — mỗi file là một "vai"

```
expense-tracker/
├── main.py                  ← ĐIỂM VÀO: python main.py — chỉ LẮP RÁP, không chứa logic
├── conftest.py              ← rỗng có chủ đích: bảo pytest tìm thấy package
├── FLOW.md                  ← file này
├── .gitignore
├── expense_tracker/         ← PACKAGE = toàn bộ code chính (cùng tên, lowercase)
│   ├── __init__.py          ← "giấy khai sinh" của package — thiếu là import gãy
│   ├── exceptions.py        ← CÁC LOẠI LỖI của app
│   ├── models.py            ← HÌNH DẠNG dữ liệu (Expense) + tự kiểm tra
│   ├── storage.py           ← lớp ĐÁY: file JSON trên đĩa (file duy nhất đụng đĩa cứng)
│   ├── service.py           ← lớp GIỮA: nghiệp vụ (thêm/tính/xoá) — bộ não
│   └── cli.py               ← lớp MẶT: menu, input(), print() — duy nhất đụng người dùng
├── tests/
│   ├── test_service.py      ← test nghiệp vụ (9 test)
│   └── test_storage.py
└── data/
    └── expenses.json        ← SINH RA LÚC CHẠY — dữ liệu người dùng (không lên git)
```

**Tầng và luật bất di bất dịch:**

```
   người dùng (bàn phím/màn hình)
        ↕  chỉ cli.py được đụng
   ┌─────────────┐
   │  cli.py     │  hỏi – in – bắt lỗi – lặp menu
   └──────┬──────┘
   ┌──────┴──────┐
   │ service.py  │  nghiệp vụ: KHÔNG print, KHÔNG đụng đĩa
   └──────┬──────┘
   ┌──────┴──────┐        ┌────────────┐
   │ storage.py  │        │ models.py  │  ← service và storage cùng dùng
   └──────┬──────┘        └────────────┘
          ↓
   data/expenses.json (đĩa cứng)
```

## 2. Bản đồ import — ai nắm ai

```
main.py ──imports──▶ cli.py ──▶ service.py ──▶ storage.py ──▶ (json, pathlib)
   │                   │            │      ▲
   │                   │            └──────┼──── models.py
   │                   └───────────────────┘
   └──▶ service.py, cli.py, storage.py

mọi file đều ──▶ exceptions.py (khi cần raise lỗi)

tests/* ──▶ service.py, storage.py, exceptions.py   (KHÔNG đụng cli.py!)
```

Đọc ngược lại ra quy tắc:
- **main.py** biết tất cả (vì nó lắp ráp).
- **cli.py** chỉ biết service (không biết JSON tồn tại).
- **service.py** biết models + storage (không biết bàn phím tồn tại).
- **storage.py** không biết ai cả — ai đưa dữ liệu nó ghi nấy.
- **tests** bỏ qua cli — vì test nghiệp vụ thì không cần bàn phím.

## 3. Luồng KHỞI ĐỘNG — khi gõ `python main.py`

```
1. Python chạy main.py, bỏ qua khối if __name__ == "__main__" (chưa tới)
2. Chạy các import trên đầu file → lần lượt tải:
      expense_tracker.cli → service → storage → models → exceptions
3. Gọi main():
      storage = JsonStorage()             # lớp đáy: trỏ tới data/expenses.json
      service = ExpenseService(storage)   # lớp giữa: được TIÊM storage vào
      run(service)                        # lớp mặt: bắt đầu vòng menu
4. run() in MENU → input("Chọn: ") → đứng chờ người dùng
```

Chú ý dòng `ExpenseService(storage)`: service KHÔNG tự tạo storage — nó được
**đưa vào từ ngoài** (dependency injection). Nhờ vậy test có thể đưa storage
trỏ tới file tạm (`tmp_path`) mà không đụng dữ liệu thật.

## 4. Luồng ĐI XUỐNG — người dùng thêm 1 khoản chi (chọn "1")

Trace thật đã chạy: **50000 / food / "com trua"**

```
cli.py   match "1" → gọi service.add(50000.0, "food", "com trua")
   │
service.add()
   │  _load_expenses():
   │     storage.load()                    # đĩa → list[dict]
   │        đọc data/expenses.json         # (chưa có file → trả [])
   │     Expense.from_dict(row) for row …  # list comprehension: dict → Expense
   │        └─ from_dict gọi validate()    # sai dữ liệu → raise ValidationError
   │  _next_id(expenses) → max(id) + 1     # sổ trống → id = 1
   │  tạo Expense(id=1, amount=50000, category="food", …)
   │  expense.validate()                   # chốt: amount > 0? category hợp lệ?
   │  expenses.append(...) 
   │  _save_expenses():
   │     [e.to_dict() for e in expenses]   # Expense → dict
storage.save(rows)                        # dict → JSON, ghi đĩa (mkdir nếu thiếu)
   │
cli.py   print(f"✅ Đã thêm #1: 50,000đ — com trua")
   │
   └── quay lại MENU (while True lặp)
```

## 5. Luồng ĐI LÊN — người dùng xem danh sách / tổng (chọn "2", "3")

```
cli.py  "2" → service.all()
service.all()  → _load_expenses()        # JSON → Expense (đi ngược luồng trên)
               → sorted(…, key=lambda e: (e.date, e.id))
cli._print_all()  → for e: print(f"  #{e.id:<3} …")   # f-string format căn cột

cli.py  "3" → service.total()    → sum(e.amount for …)   # generator expression
            → service.by_category() → dict category → tổng
cli._print_summary()  → tính % mỗi mục, in giảm dần
```

Luồng xuôi và ngược đi đúng **cùng một con đường**, chỉ ngược chiều:
`cli ⇄ service ⇄ storage ⇄ file`.

## 6. Luồng LỖI — lỗi sinh ở đâu, chết ở đâu

Bẫy lỗi có **2 lớp**, lớp nào bắt lớp đó:

```
lớp 1 (nhỏ): trong _ask_amount(), _ask_id() (cli)
   float("abc") → ValueError → raise ValidationError("'abc' không phải là số")

lớp 2 (lớn): vòng while trong run()
   try:
       match choice: …                      # toàn bộ nghiệp vụ bên trong
   except AppError as e:
       print(f"⚠️  {e}")                    # CHỐT CÙNG của mọi lỗi
```

| Ai raise | Lỗi gì | Ví dụ thật đã chạy | Kết cục |
|---|---|---|---|
| `models.validate()` | ValidationError | nhập -100 → `⚠️ Số tiền phải > 0 (đang là -100.0)` | in ra, về menu |
| `models.from_dict()` | ValidationError | JSON trong file bị hỏng 1 dòng | in ra, về menu |
| `service.delete()` | NotFoundError | xoá id không tồn tại | in ra, về menu |
| `storage.load/save()` | StorageError | file JSON bị người khác sửa hỏng | in ra, về menu |
| float()/int() gõ sai | ValueError → ValidationError | nhập "abc" thay số | in ra, về menu |
| Ctrl+C | KeyboardInterrupt | bấm Ctrl+C bất cứ lúc nào | bắt ở ngoài cùng → "Tạm biệt!" |

Điểm mấu chốt: **không một thao tác nào của người dùng làm sập chương trình** —
vì mọi đường lỗi đều chảy về `except AppError` ở `run()`.

## 7. Luồng TEST — `python -m pytest`

```
pytest quét thư mục → thấy tests/test_*.py + conftest.py ở gốc
   │
   ├── conftest.py → thêm gốc project vào sys.path → import được expense_tracker
   │
   ├── với MỖI hàm test:
   │     chạy fixture `service(tmp_path)`     # tmp_path = thư mục tạm pytest cấp
   │     → ExpenseService(JsonStorage(tạm))  # KHÔNG đụng data/ thật
   │     → gọi service.add(...) / delete(...)
   │     → assert so kết quả; sai thì pytest đánh FAIL
   │
   └── tổng hợp: 9 passed in 0.20s ✅
```

Vì sao test bỏ qua cli.py? — service "nhận dữ liệu vào, trả dữ liệu ra",
không cần bàn phím → test được. Đây chính là phần thưởng của việc chia tầng.

## 8. Concept tuần 1 nằm ở file nào (đối chiếu ROADMAP.md)

| Ngày | Concept | Nằm ở |
|---|---|---|
| 1 | biến, kiểu, f-string, input | `cli.py` (f-string format `:>12,.0f`), `models.py` |
| 2 | if/elif/match, while, list/tuple/dict/set | `cli.py` (match + while), `models.py` (VALID_CATEGORIES là tuple), `service.py` (dict totals) |
| 3 | def, type hints, import, `__main__` | `service.py` (type hints đầy đủ), `main.py` (sentinel if __name__) |
| 4 | OOP, @dataclass, method, classmethod | `models.py` (dataclass + from_dict là @classmethod), `service.py`, `storage.py` |
| 5 | try/except/raise, pathlib, JSON | `exceptions.py`, `storage.py` (path + json), `cli.py`, `models.py` (raise … from e) |
| 6 | comprehension, lambda, generator, `with` | `service.py` (list comprehension, generator max/sum), `cli.py` (lambda sort) |
| 7 | pytest, fixture, assert | `tests/` (fixture `service(tmp_path)`, `pytest.raises`) |

## 9. Lệnh chạy nhanh

```powershell
# (đứng tại C:\learning\python — thư mục được mount vào /workspace trong container)
docker compose run --rm python-dev                       # vào shell container
cd expense-tracker
python main.py                                           # chạy app (tương tác)
python -m pytest -v                                      # chạy test
python -c "import expense_tracker.service as s; print(s)"  # vọc import
```

## 10. Chuyện gì xảy ra ở các tuần sau (tại sao chia tầng từ giờ)

- **Tuần 2 (FastAPI):** thêm `api.py` thay `cli.py` — service/models/storage
  **giữ nguyên được tái dùng y nguyên**. API route chỉ là "mặt tiền mới".
- **Tuần 2 (DB):** viết `db_storage.py` kế thừa tư tưởng `storage.py` — chỉ đổi lớp đáy.
- **Tuần 3 (LLM):** gọi thêm tầng "llm.py" cạnh service — vẫn cùng một kiểu phân tầng.

---

## 11. Cập nhật Level 3 — thêm mặt tiền HTTP (`api.py`)

Thư mục thêm mới: `expense_tracker/api.py`, `tests/test_api.py`, `README.md`.
`requirements.txt` (ở thư mục gốc workspace) thêm `fastapi`, `uvicorn[standard]`, `httpx`.

### Bản đồ import sau khi thêm api.py

```
main.py ──chạy uvicorn──▶ api.py ──▶ service.py ──▶ storage.py ──▶ (json, pathlib)
                             │           │      ▲
                             │           └──────┼──── models.py
                             └── dịch lỗi ──────┘
                                AppError → HTTP 400 / 404 / 500
```

### Hai mặt tiền, một bộ não

```
   terminal:  cli.py   (input/print, match/case menu) ┐
                                                      ├─▶ service.py — GIỮ NGUYÊN
   HTTP:      api.py   (FastAPI routes, Pydantic)     ┘
```

### Luồng 1 request: `POST /expenses` (body: amount, category, note)

```
1. HTTP request vào uvicorn (cổng 8000) → route POST /expenses
2. FastAPI dùng schema ExpenseCreate validate body:
      sai schema (thiếu amount / amount ≤ 0 / category lạ) → trả 422 NGAY,
      chưa chạm tới service (đây là việc của Pydantic, khác CLI phải tự bắt)
3. create_expense(payload) → service.add(amount, category, note, date)
4. (luồng 4 ở trên: service → Expense.validate → storage → data/expenses.json)
5. Kết quả Expense → response_model ExpenseOut render JSON
6. Trả client: 201 {"id": 3, "amount": 50000.0, ...}
```

### Bảng lỗi bản API (đối chiếu bảng ở mục 6)

| Ai raise | CLI in gì | API trả gì |
|---|---|---|
| Pydantic (body sai schema) | — | **422** tự động |
| `models.validate()` | ⚠️ in ra | **400** `{detail: …}` |
| `service.get/delete()` không thấy id | ⚠️ in ra | **404** `{detail: …}` |
| `storage` đọc/ghi hỏng | ⚠️ in ra | **500** `{detail: …}` |
| gõ chữ thay vì số (ValueError) | ⚠️ in ra | **422** (query/path sai kiểu) |

### Test mới: `tests/test_api.py`

`TestClient` của FastAPI = "trình duyệt giả": `client.post("/expenses", json=…)`
là request HTTP thật (qua app thật, chỉ không có mạng). Fixture
`monkeypatch.setattr(api, "service", …)` thay service toàn cục bằng service
trỏ tới file tạm — mỗi test độc lập, không đụng `data/` thật.

---

## 12. Level 4–6 — kiến trúc đầy đủ (hiện tại)

Tài liệu `Yêu-cầu-dự-án.md` mục "Cấu trúc lúc này mở rộng thành" đã thành thật:

```
expense_tracker/
├── api/                  MẶT TIỀN HTTP
│   ├── deps.py           JWT gác cổng → object User (bài 40)
│   ├── auth.py           register/login/me (bài 37-39)
│   ├── expense.py        CRUD + lọc/sắp/phân trang + stats/monthly + audit nền (bài 43)
│   ├── category.py       danh mục
│   └── ai.py             ask / search / forecast (bài 49-55)
├── services/             NÃO NGHIỆP VỤ
│   ├── auth_service.py   luật mật khẩu, email trùng, tránh user-enumeration
│   ├── expense_service.py resolve category, stats, monthly series
│   ├── category_service.py
│   └── ai_service.py     LLM + embeddings + forecast — số từ DB, LLM chỉ diễn giải
├── repositories/         TRUY VẤN DB (bài 30)
│   ├── expense_repository.py   MỌI query lọc user_id → Authorization (bài 41)
│   ├── user_repository.py
│   └── category_repository.py  seed 4 danh mục mặc định
├── models/               BẢNG DATABASE (bài 28-29, 32)
│   ├── user.py           bcrypt hash — không lưu mật khẩu thô
│   ├── category.py       bảng riêng (hết tuple cứng) + relationship
│   └── expense.py        FK users.id + categories.id, lazy="selectin"
├── schemas/              HỢP ĐỒNG JSON (Pydantic)
│   ├── user.py           EmailStr, Token; KHÔNG bao giờ trả password_hash
│   ├── expense.py        ExpenseCreate/Update/Out/Page (phân trang)
│   ├── category.py
│   └── ai.py             Ask/Search/Forecast
└── core/                 HẠ TẦNG
    ├── config.py         pydantic-settings đọc env var 1 chỗ duy nhất
    ├── database.py       engine + SessionLocal + get_db dependency
    └── security.py       bcrypt hash/verify + JWT encode/decode

docker-compose.yml thêm service mysql:8.4 (healthcheck + volume mysql_data)
```

### Phân biệt 5 khái niệm (điều tài liệu bắt phải hiểu ở Level 4)

| Khái niệm | Trả lời câu hỏi | File |
|---|---|---|
| Model | bảng DB có cột gì, quan hệ gì | models/expense.py |
| Schema | JSON client gửi/nhận dạng gì | schemas/expense.py |
| Repository | câu lệnh SELECT/INSERT viết ở đâu | repositories/ |
| Service | luật nghiệp vụ nằm ở đâu | services/ |
| API | request/response HTTP xử lý ở đâu | api/ |

### Luồng 1 request có bảo vệ (ví dụ `GET /expenses/3`)

```
1. Header "Authorization: Bearer eyJ..." vào uvicorn
2. deps.get_current_user: OAuth2PasswordBearer tách token
   → security.decode_access_token (JWT ký bằng JWT_SECRET, check exp)
   → sai/hết hạn → AuthError → handler → 401 (chưa chạm DB)
   → đúng → db.get(User, id) → object User
3. expense.get_expense(3, user) → ExpenseService.get(user.id, 3)
4. ExpenseRepository.get(3, user_id) → SELECT ... WHERE id=3 AND user_id=...
   (lọc user_id Ở ĐÂY chính là Authorization — query sai id người khác = 404)
5. Object Expense (lazy="selectin" đã load category) → schema ExpenseOut
6. FastAPI serialize → 200 {"id":3,"category":"food",...}
   (endpoint khai báo BackgroundTasks → audit log ghi SAU khi response đi rồi)
```

### Luồng AI (ví dụ `POST /ai/ask`)

```
1. JWT → user (như trên)
2. AiService.ask(user_id, question, month)
3. stats = ExpenseService.stats(...)   ← SỐ THẬT từ MySQL (nguồn của sự thật)
4. settings.llm_api_key có key?
   ├─ CÓ: httpx POST {LLM_BASE_URL}/chat/completions
   │      prompt = luật "chỉ dùng số liệu dưới đây" + JSON số liệu + câu hỏi
   │      → LLM diễn giải → source="llm"
   └─ KHÔNG: khuôn mẫu câu từ chính số liệu đó → source="fallback"
5. Trả {"answer", "analysis" (số liệu thật), "source"} — LLM không bao giờ bịa số
   vì nó chỉ được nhìn thấy số từ DB và bị nhắc luật trong system prompt
```

### Luồng test mới

`tests/conftest.py` dùng kỹ thuật **app factory + dependency_overrides**:
`create_app(engine)` tạo app với sqlite tạm riêng mỗi test, đè `get_db`.
→ 30+ test chạy trong ~2 giây, không cần MySQL đang bật, không đụng dữ liệu thật.
Test AI dùng monkeypatch thay `settings.llm_api_key`/`_call_llm`/`_embed`
→ kiểm tra được cả nhánh "có key" mà không tốn tiền gọi LLM thật.


