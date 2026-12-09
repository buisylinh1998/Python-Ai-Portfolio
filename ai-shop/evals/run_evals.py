"""AGENT EVALUATION (tuần 7) — đo độ chính xác của agent khi CHỌN TOOL.

Chạy (trong container, tại ai-shop/):
    python evals/run_evals.py

Ý nghĩa: AI đúng "kiểu ChatGPT" là chưa đủ — agent PHẢI chọn đúng tool cho
đúng ý định, nếu không mọi câu trả lời đều sai nguồn. Bộ case này chạy offline
(chế độ fallback, không tốn quota) và in điểm accuracy từng case.

Production nâng cấp: thêm bộ case cho nhánh LLM (chạy định kỳ, tốn quota),
đo thêm chất lượng câu trả lời (LLM-as-judge) — đó là "Agent Evaluation" đầy đủ.
"""
import asyncio
import json
import sys
from pathlib import Path

# cho phép chạy: python evals/run_evals.py (từ ai-shop/) — thêm gốc project vào path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from ai_shop.core.database import Base
from ai_shop.repositories import CategoryRepository
from ai_shop.services.agent_service import AgentService

CASES_FILE = Path(__file__).parent / "eval_cases.json"


async def run() -> float:
    # DB sqlite trong bộ nhớ — chỉ cần đủ để tool chạy không lỗi
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    db = sessionmaker(bind=engine, expire_on_commit=False)()
    CategoryRepository(db).seed_defaults()

    cases = json.loads(CASES_FILE.read_text(encoding="utf-8"))["cases"]
    service = AgentService(db)

    passed = 0
    for case in cases:
        result = await service.ask(case["question"])
        chosen = result["tool_trace"][0]["tool"] if result["tool_trace"] else "(không gọi tool)"
        ok = chosen == case["expected_tool"]
        passed += ok
        print(f"{'✅' if ok else '❌'} {case['question']:<45} → {chosen} (kỳ vọng: {case['expected_tool']})")

    accuracy = passed / len(cases) * 100
    print(f"\n📊 Accuracy: {passed}/{len(cases)} = {accuracy:.0f}%")
    db.close()
    engine.dispose()
    return accuracy


if __name__ == "__main__":
    asyncio.run(run())
