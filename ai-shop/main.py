"""Điểm vào — python main.py → API tại http://localhost:8000 (Swagger: /docs)."""
import uvicorn

if __name__ == "__main__":
    uvicorn.run("ai_shop.main:app", host="0.0.0.0", port=8000)
