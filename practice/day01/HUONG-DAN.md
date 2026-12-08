# Ngày 1 — Cú pháp đầu tiên: biến, kiểu dữ liệu, f-string, input

## Mục tiêu hôm nay

1. Chạy được chương trình Python đầu tiên **trong container**
2. Hiểu: biến, kiểu dữ liệu, f-string, input từ bàn phím
3. Nắm 2 khác biệt tư duy lớn nhất so với Go: **dynamic typing** và **thụt đầu dòng là cú pháp**

## Phần A — Vào môi trường

- **Đường VS Code:** đã "Reopen in Container" → mở terminal (`Ctrl+` `) là đang trong container.
- **Đường compose:** `docker compose run --rm python-dev` → vào shell trong container.

Kiểm tra (2 lệnh này phải chạy được):

```bash
python --version    # Python 3.13.x
pip --version       # pip 24.x
```

Chạy bài hôm nay: `python practice/day01/main.py`

> **venv là gì, có cần không?** Trong container, bản thân container đã là môi trường
> cô lập riêng của project (≈ venv khổng lồ). Khái niệm `python -m venv .venv` dùng
> khi chạy Python NGÓAI container — ta học kỹ ở Ngày 6, hôm nay chưa cần.

## Phần B — Bảng dịch Go → Python

| Go | Python | Ghi chú |
|---|---|---|
| `var name string = "An"` | `name = "An"` | Không khai báo kiểu — biến là nhãn dán vào giá trị |
| `name := "An"` | `name = "An"` | Python chỉ dùng `=` |
| `fmt.Println("hi", name)` | `print("hi", name)` | `print` tự xuống dòng |
| `fmt.Sprintf("Tuổi: %d", age)` | `f"Tuổi: {age}"` | f-string — trong `{}` đặt biểu thức nào cũng được |
| `bufio.NewScanner(os.Stdin)` | `name = input("Câu hỏi: ")` | `input()` **LUÔN trả về chuỗi** |
| `strconv.Atoi(s)` | `int(s)` | chuỗi số → int; `float(s)` → số thực |
| `nil` | `None` | "không có gì" |
| `// bình luận` | `# bình luận` | |
| `{ }` bao khối lệnh | **thụt đầu dòng 4 spaces** | sai thụt = lỗi cú pháp thật sự |

**Kiểu cơ bản:** `int`, `float`, `str`, `bool` (⚠️ viết hoa `True`/`False`, không phải `true`), `None`.

**Khác biệt tư duy số 1:** Go bắt lỗi kiểu lúc compile. Python không — `"25" + 1` compile ầm ầm,
chạy tới đâu gãy tới đó (TypeError lúc runtime). Vì vậy người ta viết **type hints** (`age: int = 25`)
— chỉ là ghi chú cho người và công cụ đọc, Python không ép. Còn kiểm tra dữ liệu từ ngoài vào
(input người dùng, API...) là việc của code bạn — tuần 2 sẽ gặp Pydantic chuyên làm chuyện đó.

## Phần C — Đề bài (làm trong `main.py`, KHÔNG mở solution trước)

1. **Lời chào:** hỏi tên + tuổi, in ra `Chào An, bạn 25 tuổi, sinh khoảng năm 2001.`
   *(năm hiện tại lấy từ biến `CURRENT_YEAR` đã có sẵn trong file)*
2. **BMI:** hỏi cân nặng (kg) + chiều cao (m), in BMI **2 chữ số thập phân** — gợi ý `f"{bmi:.2f}"`,
   kèm đánh giá: `< 18.5` → "Thiếu cân", `18.5–24.9` → "Bình thường", còn lại → "Thừa cân"
3. **Đổi thời gian:** hỏi số phút, in `150 phút = 2 giờ 30 phút` (dùng `//` chia nguyên + `%` lấy dư — y hệt Go)
4. **Nâng cao — máy tính:** nhập 2 số + phép toán (`+ - * /`), in kết quả; chia cho 0 thì in thông báo thay vì để gãy

**Xong Ngày 1 khi:** cả 4 bài chạy đúng, và bạn trả lời miệng được — *tại sao `input()` xong phải
`int()` mới cộng số được?*
