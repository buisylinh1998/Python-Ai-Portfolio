"""Router data analysis — upload dataset + các operation whitelist + chart."""
from fastapi import APIRouter, Depends, UploadFile
from pydantic import BaseModel, Field

from ..core.database import get_db
from ..core.exceptions import ValidationError
from ..security.deps import get_current_user
from ..auth.models import User
from .service import DataAnalysisService

router = APIRouter(prefix="/data", tags=["data analysis"])


class AnalyzeRequest(BaseModel):
    operation: str = Field(description="describe/head/columns/groupby_agg/filter_equals/sort_values")
    params: dict = Field(default_factory=dict)


class ChartRequest(BaseModel):
    kind: str = Field(default="bar", description="bar | line")
    labels_col: str
    values_col: str


@router.post("/upload", status_code=201, summary="Upload CSV/Excel → dataset để phân tích")
async def upload_dataset(file: UploadFile, user: User = Depends(get_current_user), db=Depends(get_db)):
    data = await file.read()
    if not data:
        raise ValidationError("File rỗng")
    # upload() là sync (pandas đọc trong threadpool) — không await
    return DataAnalysisService(db, user).upload(file.filename, data)


@router.get("/{dataset_id}/summary", summary="Tổng quan dataset (shape, nulls, preview)")
def dataset_summary(dataset_id: int, user: User = Depends(get_current_user), db=Depends(get_db)):
    return DataAnalysisService(db, user).summary(dataset_id)


@router.post("/{dataset_id}/analyze", summary="Chạy operation từ whitelist (an toàn — không exec)")
def analyze_dataset(
    dataset_id: int,
    payload: AnalyzeRequest,
    user: User = Depends(get_current_user),
    db=Depends(get_db),
):
    return DataAnalysisService(db, user).analyze(dataset_id, payload.operation, payload.params)


@router.post("/{dataset_id}/chart", summary="Tạo chart Plotly (JSON spec cho frontend)")
def dataset_chart(dataset_id: int, payload: ChartRequest, user: User = Depends(get_current_user), db=Depends(get_db)):
    return DataAnalysisService(db, user).chart(dataset_id, payload.kind, payload.labels_col, payload.values_col)
