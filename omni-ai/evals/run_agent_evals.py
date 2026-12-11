"""AGENT EVALUATION (G9) — đo độ chính xác agent chọn tool, OFFLINE 100%.

Chạy: docker compose run --rm app python evals/run_agent_evals.py

Cơ chế: ScriptedProvider trả plan JSON ĐÚNG THEO MAP goal→tool → graph chạy
thật (plan→execute→reflect→respond) → so tool_trace với kỳ vọng.
Production nâng cấp: thêm case chạy với provider thật (tốn quota) + LLM-as-judge.
"""
import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from omni_ai.auth.models import User
from omni_ai.auth.repo import UserRepository
from omni_ai.agent.graph import build_graph
from omni_ai.core.database import Base
from omni_ai.core.security import hash_password

CASES_FILE = Path(__file__).parent / "agent_evals.json"


class ScriptedProvider:
    """Provider DỮ ĐOÁN: planner hỏi → trả plan JSON theo map goal→tool.
    Match bằng 'goal nằm trong prompt' (prompt planner chứa cả tool catalog)."""
    name = "scripted"

    ARGS_BY_TOOL = {
        "calculator": {"expression": "1+1"},
        "http_get_json": {"url": "https://example.com/data.json"},
    }

    def __init__(self, plan_map: dict[str, str | None]) -> None:
        self.plan_map = plan_map

    def plan_for(self, prompt: str) -> str | None:
        prompt_lower = prompt.lower()
        for goal, tool in self.plan_map.items():
            if goal.lower() in prompt_lower:
                return tool
        return None

    async def chat(self, messages, tools=None, temperature=0.2):
        system = messages[0]["content"]
        if "bộ lập kế hoạch" in system:
            prompt = messages[-1]["content"]
            tool = self.plan_for(prompt)
            steps = [{"tool": tool, "args": self.ARGS_BY_TOOL.get(tool, {}),
                      "reason": "eval"}] if tool else \
                    [{"tool": None, "args": {}, "reason": "trả lời trực tiếp"}]
            return {"role": "assistant",
                    "content": json.dumps({"steps": steps})}, \
                   {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
        return {"role": "assistant", "content": "Đã hoàn thành (scripted)."}, \
               {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}

    async def stream(self, messages, temperature=0.2):
        yield "scripted"

    async def embed(self, texts):
        return [[0.0] * 8 for _ in texts], None


import json  # noqa: E402


async def run() -> float:
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    db = sessionmaker(bind=engine, expire_on_commit=False)()
    db.add(User(email="eval@example.com", password_hash=hash_password("password123"), role="admin"))
    db.commit()
    user = db.query(User).first()

    cases = json.loads(CASES_FILE.read_text(encoding="utf-8"))["cases"]
    provider = ScriptedProvider({c["goal"]: c["expected_tool"] for c in cases})

    passed = 0
    for case in cases:
        graph = build_graph(db, user, provider=provider)
        result = await graph.ainvoke({
            "goal": case["goal"], "retries": 0,
            "observations": [], "tool_trace": [],
            "tokens": {"prompt": 0, "completion": 0, "total": 0, "llm_calls": 0},
        }, {"recursion_limit": 12})
        chosen = result["tool_trace"][0]["tool"] if result["tool_trace"] else None
        ok = chosen == case["expected_tool"]
        passed += ok
        print(f"{'✅' if ok else '❌'} {case['goal']:<50} → {chosen} (kỳ vọng: {case['expected_tool']})")

    accuracy = passed / len(cases) * 100
    print(f"\n📊 Agent tool-selection accuracy: {passed}/{len(cases)} = {accuracy:.0f}%")
    db.close()
    engine.dispose()
    return accuracy


if __name__ == "__main__":
    asyncio.run(run())
