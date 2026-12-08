"""Level 6 — AI cho Expense Tracker (bài 46-55).

NGUYÊN TẮC SỐ 1 của cả file này (đúng như Yêu-cầu-dự-án.md ghi):
    SỐ LIỆU tính từ DATABASE — LLM chỉ DIỄN GIẢI, không bịa số.
Vì vậy mỗi tính năng đều có 2 chế độ:
    có LLM_API_KEY  → gọi LLM/embeddings qua HTTP (OpenAI-compatible)
    không có key    → FALLBACK cục bộ (khuôn mẫu câu + tìm từ khoá),
                      app vẫn chạy để học và demo không cần tiền.

Bài 46 numpy  → cosine similarity khi so vector embeddings.
Bài 47 pandas → bảng tháng để dự đoán (tail/mean thay vòng lặp tay).
Bài 48 ML     → "dự đoán chi tiêu" = trung bình các tháng gần nhất (baseline
                hợp lý cho dữ liệu nhỏ; sklearn mới là bước tiếp theo).
Bài 49-50     → _call_llm + prompt có luật "chỉ dùng số liệu được cung cấp".
Bài 51-53     → _embed (embeddings) + so cosine (thay vector DB ở quy mô nhỏ;
                chuyển Chroma/pgvector khi dữ liệu lớn).
Bài 54 agent  → xem api/ai.py: LLM chọn TOOL nào gọi (stats/search/forecast).
"""
from __future__ import annotations

import json
from datetime import date

import httpx
import numpy as np
import pandas as pd

from ..core.config import settings
from ..exceptions import LLMError, ValidationError
from .expense_service import ExpenseService

_SYSTEM_PROMPT = (
    "Bạn là trợ lý phân tích chi tiêu cá nhân. Quy tắc bắt buộc: CHỈ dùng các "
    "số liệu JSON được cung cấp để trả lời, tuyệt đối không tự bịa số. Trả lời "
    "ngắn gọn bằng tiếng Việt, tối đa 3 câu."
)


class AiService:
    def __init__(self, expenses: ExpenseService) -> None:
        self.expenses = expenses

    # ==========================================================
    # 1) ASK — hỏi đáp về chi tiêu (tính toán bằng DB, diễn giải bằng LLM)
    # ==========================================================

    def ask(self, user_id: int, question: str, month: str | None = None) -> dict:
        # BƯỚC 1: số liệu thật từ database — nguồn của sự thật
        analysis = self.expenses.stats(user_id, month=month)

        # BƯỚC 2: diễn giải — LLM nếu có key, khuôn mẫu nếu không
        if settings.llm_api_key:
            answer = self._call_llm(question, analysis)
            source = "llm"
        else:
            answer = self._fallback_answer(analysis)
            source = "fallback"

        return {"answer": answer, "analysis": analysis, "source": source}

    def _call_llm(self, question: str, analysis: dict) -> str:
        """Gọi chat/completions của API tương thích OpenAI (OpenAI/OpenRouter/Gemini...)."""
        user_message = (
            f"Câu hỏi: {question}\n\n"
            f"Số liệu từ database (nguồn duy nhất được phép dùng):\n"
            f"{json.dumps(analysis, ensure_ascii=False)}"
        )
        try:
            response = httpx.post(
                f"{settings.llm_base_url}/chat/completions",
                headers={"Authorization": f"Bearer {settings.llm_api_key}"},
                json={
                    "model": settings.llm_model,
                    "messages": [
                        {"role": "system", "content": _SYSTEM_PROMPT},
                        {"role": "user", "content": user_message},
                    ],
                    "temperature": 0.2,  # số liệu → trả lời ổn định, không sáng tạo
                },
                timeout=30,
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"].strip()
        except (httpx.HTTPError, KeyError, IndexError, ValueError) as e:
            raise LLMError(f"Gọi LLM thất bại: {e}") from e

    @staticmethod
    def _fallback_answer(analysis: dict) -> str:
        """Không có key: tự diễn giải bằng khuôn mẫu — vẫn đúng số, chỉ khô khan hơn."""
        if analysis["count"] == 0:
            prefix = f"trong tháng {analysis['month']} " if analysis["month"] else ""
            return f"Bạn chưa có khoản chi nào {prefix}trong sổ."
        top_category, top_amount = max(analysis["by_category"].items(), key=lambda kv: kv[1])
        percent = top_amount / analysis["total"] * 100
        scope = f"trong tháng {analysis['month']}" if analysis["month"] else "tổng cộng"
        return (
            f"{scope.capitalize()} bạn chi {analysis['total']:,.0f}đ cho "
            f"{analysis['count']} khoản. Mục cao nhất là '{top_category}' "
            f"({top_amount:,.0f}đ, ≈ {percent:.0f}% tổng chi). "
            "(Trả lời cục bộ — chưa cấu hình LLM_API_KEY trong .env.)"
        )

    # ==========================================================
    # 2) SEARCH — tìm "tinh thần" (semantic) trong ghi chú khoản chi
    # ==========================================================

    def search_notes(self, user_id: int, query: str, limit: int = 5) -> dict:
        rows = self.expenses.list(user_id, limit=100000, offset=0)[0]  # mọi khoản của user
        if not rows:
            raise ValidationError("Chưa có khoản chi nào để tìm kiếm")

        if not settings.llm_api_key:
            return self._keyword_search(query, rows, limit)
        return self._semantic_search(query, rows, limit)

    @staticmethod
    def _keyword_search(query: str, rows, limit: int) -> dict:
        needle = query.strip().lower()
        items = [
            {
                "id": e.id, "amount": e.amount, "category": e.category,
                "note": e.note, "date": str(e.date), "score": 1.0,
            }
            for e in rows
            if needle in (e.note or "").lower()
        ][:limit]
        return {"query": query, "mode": "keyword (fallback)", "items": items}

    def _semantic_search(self, query: str, rows, limit: int) -> dict:
        # Bài 51: biến chữ thành vector; bài 46: numpy so cosine.
        # (Quy mô nhỏ: so trực tiếp trong bộ nhớ. Dữ liệu lớn → Chroma/pgvector.)
        notes = [e.note or "" for e in rows]
        vectors = self._embed([query, *notes])          # (1+N, D) đã chuẩn hoá
        # (N,D) @ (D,) → (N,) similarity — vector đã chuẩn hoá nên dot = cosine
        similarities = vectors[1:] @ vectors[0]
        order = np.argsort(-similarities)[:limit]

        items = []
        for idx in order:
            if similarities[idx] <= 0:  # âm = không liên quan → cắt bỏ
                break
            e = rows[int(idx)]
            items.append(
                {
                    "id": e.id, "amount": e.amount, "category": e.category,
                    "note": e.note, "date": str(e.date),
                    "score": round(float(similarities[idx]), 3),
                }
            )
        return {"query": query, "mode": "semantic (embeddings)", "items": items}

    def _embed(self, texts: list[str]) -> np.ndarray:
        try:
            response = httpx.post(
                f"{settings.llm_base_url}/embeddings",
                headers={"Authorization": f"Bearer {settings.llm_api_key}"},
                json={"model": "text-embedding-3-small", "input": texts},
                timeout=30,
            )
            response.raise_for_status()
            data = response.json()["data"]
        except (httpx.HTTPError, KeyError, IndexError, ValueError) as e:
            raise LLMError(f"Gọi embeddings thất bại: {e}") from e

        vectors = np.array(
            [item["embedding"] for item in sorted(data, key=lambda d: d["index"])],
            dtype=float,
        )
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        return vectors / norms  # chuẩn hoá → dot product chính là cosine

    # ==========================================================
    # 3) FORECAST — dự đoán chi tiêu tháng tới (bài 48, pandas + numpy)
    # ==========================================================

    def forecast(self, user_id: int, window: int = 3) -> dict:
        """Dự đoán tháng tới = trung bình động `window` tháng gần nhất.

        Đây là "baseline model" — đơn giản, dễ giải thích, là điểm bắt đầu
        chuẩn trước khi nghĩ tới sklearn/ARIMA.
        """
        series = self.expenses.monthly_series(user_id)
        if not series:
            raise ValidationError("Chưa có dữ liệu chi tiêu để dự đoán")

        # pandas: tuần tự hoá các tháng thành bảng rồi tính trung bình cửa sổ cuối
        df = pd.DataFrame({"month": list(series), "total": list(series.values())})
        recent = df.tail(window)
        total_estimate = float(recent["total"].mean())

        # ước lượng theo danh mục: trung bình phần của mỗi danh mục trong các tháng gần nhất
        by_month_category = self.expenses.monthly_by_category(user_id)
        recent_months = [m for m in by_month_category if m in set(recent["month"])]
        by_category: dict[str, float] = {}
        for month in recent_months:
            for category, amount in by_month_category[month].items():
                by_category[category] = by_category.get(category, 0.0) + amount / len(recent_months)

        next_month = self._next_month(recent["month"].iloc[-1])
        return {
            "next_month": next_month,
            "based_on_months": list(recent["month"]),
            "total_estimate": round(total_estimate, 2),
            "by_category": {k: round(v, 2) for k, v in sorted(by_category.items(), key=lambda kv: -kv[1])},
        }

    @staticmethod
    def _next_month(month: str) -> str:
        year, m = int(month[:4]), int(month[5:7])
        if m == 12:
            return f"{year + 1}-01"
        return f"{year}-{m + 1:02d}"
