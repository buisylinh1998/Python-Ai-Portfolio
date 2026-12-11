"""Router memory — preferences + facts CRUD (mỗi user chỉ đụng dữ liệu của mình)."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from ..auth.models import User
from ..core.database import get_db
from ..security.deps import get_current_user
from .service import MemoryService

router = APIRouter(prefix="/memory", tags=["memory"])


class PreferenceRequest(BaseModel):
    key: str = Field(min_length=1, max_length=100)
    value: str = Field(min_length=1, max_length=500)


class FactRequest(BaseModel):
    content: str = Field(min_length=1, max_length=300, description='vd: "Tên tôi là Nam"')


@router.get("", summary="Toàn bộ memory của tôi (preferences + facts)")
def my_memory(user: User = Depends(get_current_user), db=Depends(get_db)):
    memory = MemoryService(db, user)
    return {
        "preferences": memory.preferences(),
        "facts": [{"id": f.id, "content": f.content} for f in memory.facts()],
    }


@router.put("/preferences/{key}", summary="Đặt/cập nhật preference")
def set_preference(key: str, payload: PreferenceRequest, user: User = Depends(get_current_user), db=Depends(get_db)):
    pref = MemoryService(db, user).set_preference(key, payload.value)
    return {"key": key, "value": pref.value}


@router.delete("/preferences/{key}", summary="Xoá preference")
def delete_preference(key: str, user: User = Depends(get_current_user), db=Depends(get_db)):
    return MemoryService(db, user).delete_preference(key)


@router.post("/facts", status_code=201, summary="Thêm fact dài hạn")
def add_fact(payload: FactRequest, user: User = Depends(get_current_user), db=Depends(get_db)):
    fact = MemoryService(db, user).add_fact(payload.content)
    return {"id": fact.id, "content": fact.content}


@router.delete("/facts/{fact_id}", summary="Xoá fact")
def delete_fact(fact_id: int, user: User = Depends(get_current_user), db=Depends(get_db)):
    return MemoryService(db, user).delete_fact(fact_id)
