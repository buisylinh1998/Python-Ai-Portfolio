"""AGENT EVALUATION trong pytest — độ chính xác chọn tool phải đạt 100%.

Nếu fail → ai đó vừa phá routing (từ khoá, ranh giới từ, nhánh mới...) —
đây chính là "lưới an toàn" mà Agent Evaluation tuần 7 hướng tới.
Chạy bộ eval đầy đủ ở ngoài pytest: python evals/run_evals.py
"""
import asyncio
import json
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from ai_shop.core.database import Base
from ai_shop.repositories import CategoryRepository
from ai_shop.services.agent_service import AgentService

CASES = json.loads(
    (Path(__file__).parent.parent / "evals" / "eval_cases.json").read_text(encoding="utf-8")
)["cases"]


def test_agent_tool_routing_accuracy():
    """10/10 case phải chọn đúng tool — sai 1 case là fail kèm báo cáo cụ thể."""

    async def run_cases() -> list[str]:
        engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
        Base.metadata.create_all(engine)
        db = sessionmaker(bind=engine, expire_on_commit=False)()
        CategoryRepository(db).seed_defaults()
        service = AgentService(db)

        wrong = []
        for case in CASES:
            result = await service.ask(case["question"])
            chosen = result["tool_trace"][0]["tool"] if result["tool_trace"] else "(không gọi tool)"
            if chosen != case["expected_tool"]:
                wrong.append(f"{case['question']!r} → {chosen} (cần {case['expected_tool']})")

        db.close()
        engine.dispose()
        return wrong

    wrong = asyncio.run(run_cases())
    assert not wrong, f"Routing sai {len(wrong)}/{len(CASES)} case:\n" + "\n".join(wrong)
