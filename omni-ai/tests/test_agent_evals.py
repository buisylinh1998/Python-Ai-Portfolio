"""G9 test — Agent Evaluation: ScriptedProvider chạy offline, routing phải 100%."""
import asyncio
import json
import sys
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, str(Path(__file__).parent.parent / "evals"))
from run_agent_evals import ScriptedProvider  # noqa: E402

from omni_ai.agent.graph import build_graph
from omni_ai.core.database import Base
from omni_ai.core.security import hash_password
from omni_ai.auth.models import User

CASES = json.loads(
    (Path(__file__).parent.parent / "evals" / "agent_evals.json").read_text(encoding="utf-8")
)["cases"]


def test_agent_tool_selection_accuracy():
    """Toàn bộ case phải chọn đúng tool — sai 1 là regression routing (giống ai-shop evals)."""

    async def run_cases() -> list[str]:
        engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
        Base.metadata.create_all(engine)
        db = sessionmaker(bind=engine, expire_on_commit=False)()
        db.add(User(email="eval@example.com",
                    password_hash=hash_password("password123"), role="admin"))
        db.commit()
        user = db.query(User).first()

        provider = ScriptedProvider({c["goal"]: c["expected_tool"] for c in CASES})
        wrong = []
        for case in CASES:
            graph = build_graph(db, user, provider=provider)
            result = await graph.ainvoke({
                "goal": case["goal"], "retries": 0,
                "observations": [], "tool_trace": [],
                "tokens": {"prompt": 0, "completion": 0, "total": 0, "llm_calls": 0},
            }, {"recursion_limit": 12})
            chosen = result["tool_trace"][0]["tool"] if result["tool_trace"] else None
            if chosen != case["expected_tool"]:
                wrong.append(f"{case['goal']!r} → {chosen} (cần {case['expected_tool']})")

        db.close()
        engine.dispose()
        return wrong

    wrong = asyncio.run(run_cases())
    assert not wrong, f"Agent routing sai {len(wrong)}/{len(CASES)}:\n" + "\n".join(wrong)


def test_audit_log_written_on_tool_execution(client, admin_headers):
    """G9 audit: chạy tool → audit_logs phải có bản ghi (admin xem qua endpoint)."""
    client.post("/tools/calculator/execute",
                json={"args": {"expression": "1+1"}}, headers=admin_headers)
    res = client.get("/auth/admin/audit?limit=10", headers=admin_headers)
    assert res.status_code == 200
    actions = [r["action"] for r in res.json()]
    assert "tool_execute" in actions
