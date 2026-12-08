"""ĐIỂM VÀO của project (Level 4+: mặc định khởi động HTTP API + MySQL).

Chạy:               python main.py     → API tại http://localhost:8000
Swagger UI:         http://localhost:8000/docs
"""
import uvicorn

if __name__ == "__main__":
    # String "expense_tracker.main:app" (không phải object) để uvicorn tự import
    # — cách viết này cho phép bật --reload (tự chạy lại khi sửa code) sau này.
    uvicorn.run("expense_tracker.main:app", host="0.0.0.0", port=8000)
