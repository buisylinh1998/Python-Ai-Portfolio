"""MEMORY SERVICE (G8) — Context Management.

context_fragment() là hàm được CHAT gọi mỗi lượt: ghép preferences + facts
thành 1 system message ngắn → Gemini "biết" người dùng qua các phiên.
Giới hạn chặt (500 ký tự) để không nuốt context window.

add_fact được chat tự động gọi? — Không (tránh trôi phiền). User tự quản facts
qua endpoint; G9 có thể thêm trích xuất fact tự động bằng LLM.
"""
import logging

from sqlalchemy.orm import Session

from .models import UserFact, UserPreference

logger = logging.getLogger(__name__)

_MAX_CONTEXT_CHARS = 500
_MAX_FACTS = 20


class MemoryService:
    def __init__(self, db: Session, user) -> None:
        self.db = db
        self.user = user

    # ---------- Preferences ----------

    def preferences(self) -> dict[str, str]:
        rows = (
            self.db.query(UserPreference)
            .filter(UserPreference.user_id == self.user.id)
            .all()
        )
        return {p.key: p.value for p in rows}

    def set_preference(self, key: str, value: str) -> UserPreference:
        existing = (
            self.db.query(UserPreference)
            .filter(UserPreference.user_id == self.user.id, UserPreference.key == key)
            .first()
        )
        if existing:
            existing.value = value
            self.db.commit()
            self.db.refresh(existing)
            return existing
        pref = UserPreference(user_id=self.user.id, key=key, value=value)
        self.db.add(pref)
        self.db.commit()
        self.db.refresh(pref)
        return pref

    def delete_preference(self, key: str) -> dict:
        pref = (
            self.db.query(UserPreference)
            .filter(UserPreference.user_id == self.user.id, UserPreference.key == key)
            .first()
        )
        if pref is None:
            from ..core.exceptions import NotFoundError
            raise NotFoundError(f"Không có preference '{key}'")
        self.db.delete(pref)
        self.db.commit()
        return {"deleted": key}

    # ---------- Facts (long-term memory) ----------

    def facts(self) -> list[UserFact]:
        return (
            self.db.query(UserFact)
            .filter(UserFact.user_id == self.user.id)
            .order_by(UserFact.id.desc())
            .limit(_MAX_FACTS)
            .all()
        )

    def add_fact(self, content: str) -> UserFact:
        from ..core.exceptions import ValidationError
        from ..security.guardrails import sanitize
        clean = sanitize(content, max_length=300)
        if not clean:
            raise ValidationError("Nội dung fact rỗng sau khi làm sạch")
        fact = UserFact(user_id=self.user.id, content=clean)
        self.db.add(fact)
        self.db.commit()
        self.db.refresh(fact)
        return fact

    def delete_fact(self, fact_id: int) -> dict:
        fact = (
            self.db.query(UserFact)
            .filter(UserFact.id == fact_id, UserFact.user_id == self.user.id)
            .first()
        )
        if fact is None:
            from ..core.exceptions import NotFoundError
            raise NotFoundError(f"Không có fact id={fact_id}")
        self.db.delete(fact)
        self.db.commit()
        return {"deleted": fact_id}

    # ---------- CONTEXT FRAGMENT — chat gọi mỗi lượt ----------

    def context_fragment(self) -> str:
        """Ghép preferences + facts thành 1 đoạn ngắn để chèn system message."""
        prefs = self.preferences()
        facts = self.facts()
        parts = []
        if prefs:
            parts.append("Cài đặt người dùng: " + "; ".join(f"{k}={v}" for k, v in prefs.items()))
        if facts:
            parts.append("Đã biết về người dùng: " + "; ".join(f.content for f in facts[:10]))
        fragment = "\n".join(parts)[:_MAX_CONTEXT_CHARS]
        if fragment:
            logger.info("[Memory] context %d ký tự cho user %s", len(fragment), self.user.id)
        return fragment
