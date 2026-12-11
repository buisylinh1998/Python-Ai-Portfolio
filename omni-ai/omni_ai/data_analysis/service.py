"""DATA ANALYSIS SERVICE (G6) — Pandas SANDBOX: không exec(), không eval().

Quyết định an toàn quan trọng nhất của module: AI/người dùng KHÔNG gửi code
Python để chạy. Họ chọn OPERATION từ whitelist (mỗi operation có handler tự
viết, kiểm tra tham số) → không tồn tại đường dẫn thực thi code lạ.

DATAFRAME STORE: in-memory dict keyed (user_id, dataset_id) — demo.
Giới hạn đã ghi rõ: restart mất dữ liệu frame (metadata vẫn ở PG), nhiều
instance không chia sẻ. Production: DuckDB/Postgres bảng staging + query SQL.
"""
import io
import logging

import pandas as pd

from ..core.exceptions import NotFoundError, ValidationError
from .models import Dataset

logger = logging.getLogger(__name__)

_FRAMES: dict[tuple[int, int], "pd.DataFrame"] = {}
_MAX_ROWS = 50_000
_MAX_BYTES = 5 * 1024 * 1024


def load_dataframe(user_id: int, dataset_id: int) -> pd.DataFrame:
    key = (user_id, dataset_id)
    frame = _FRAMES.get(key)
    if frame is None:
        raise NotFoundError(f"Dataset {dataset_id} không còn trong bộ nhớ (restart mất frame — giới hạn demo)")
    return frame


def _register(user_id: int, dataset_id: int, df: pd.DataFrame) -> None:
    _FRAMES[(user_id, dataset_id)] = df


# ---------- OPERATION WHITELIST — mỗi op có handler riêng, kiểm tra tham số ----------

def _op_describe(df: pd.DataFrame, params: dict) -> dict:
    return {"description": jsonable(df.describe(include="all"))}


def _op_head(df: pd.DataFrame, params: dict) -> dict:
    n = int(params.get("n", 5))
    if not 1 <= n <= 100:
        raise ValidationError("n phải trong [1, 100]")
    return {"rows": jsonable(df.head(n))}


def _op_columns(df: pd.DataFrame, params: dict) -> dict:
    return {"columns": [{"name": c, "dtype": str(t), "nulls": int(df[c].isna().sum())}
                        for c, t in df.dtypes.items()]}


def _op_groupby_agg(df: pd.DataFrame, params: dict) -> dict:
    by = str(params.get("by", ""))
    column = str(params.get("column", ""))
    agg = str(params.get("agg", "sum"))
    if by not in df.columns or column not in df.columns:
        raise ValidationError(f"by/column phải là cột có sẵn. Cột hiện có: {list(df.columns)}")
    if agg not in ("sum", "mean", "count", "min", "max"):
        raise ValidationError("agg phải là: sum/mean/count/min/max")
    grouped = df.groupby(by)[column].agg(agg).sort_values(ascending=False)
    return {"by": by, "agg": agg, "column": column,
            "results": [{"key": str(k), "value": round(float(v), 4)} for k, v in grouped.head(50).items()]}


def _op_filter_equals(df: pd.DataFrame, params: dict) -> dict:
    column = str(params.get("column", ""))
    value = params.get("value")
    if column not in df.columns:
        raise ValidationError(f"Không có cột '{column}'")
    filtered = df[df[column].astype(str) == str(value)]
    return {"matched": len(filtered), "rows": jsonable(filtered.head(20))}


def _op_sort_values(df: pd.DataFrame, params: dict) -> dict:
    column = str(params.get("column", ""))
    ascending = bool(params.get("ascending", True))
    if column not in df.columns:
        raise ValidationError(f"Không có cột '{column}'")
    ordered = df.sort_values(column, ascending=ascending).head(50)
    return {"rows": jsonable(ordered), "sorted_by": column}


OPERATIONS = {
    "describe": _op_describe,
    "head": _op_head,
    "columns": _op_columns,
    "groupby_agg": _op_groupby_agg,
    "filter_equals": _op_filter_equals,
    "sort_values": _op_sort_values,
}


class DataAnalysisService:
    def __init__(self, db, user) -> None:
        self.db = db          # session injected (get_db) — dùng cho bảng datasets
        self.user = user

    def upload(self, filename: str, data: bytes) -> dict:
        if len(data) > _MAX_BYTES:
            raise ValidationError("File vượt 5MB")
        import io as _io
        name = filename.lower()
        if name.endswith(".csv"):
            df = pd.read_csv(_io.BytesIO(data))
        elif name.endswith((".xlsx", ".xls")):
            df = pd.read_excel(_io.BytesIO(data))
        else:
            raise ValidationError("Chỉ hỗ trợ .csv / .xlsx / .xls")
        if len(df) > _MAX_ROWS:
            raise ValidationError(f"Dataset vượt {_MAX_ROWS} dòng (giới hạn sandbox demo)")

        from .models import Dataset as DatasetModel
        record = DatasetModel(user_id=self.user.id, filename=filename,
                              rows=len(df), columns=str(list(df.columns)))
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)

        _register(self.user.id, record.id, df)
        return {"id": record.id, "filename": filename,
                "rows": len(df), "columns": [str(c) for c in df.columns]}

    def _require_frame(self, dataset_id: int) -> pd.DataFrame:
        return load_dataframe(self.user.id, dataset_id)

    def summary(self, dataset_id: int) -> dict:
        df = self._require_frame(dataset_id)
        return {
            "dataset_id": dataset_id,
            "rows": len(df),
            "columns": [str(c) for c in df.columns],
            "nulls_per_column": {str(c): int(df[c].isna().sum()) for c in df.columns},
            "preview": jsonable(df.head(5)),
        }

    def analyze(self, dataset_id: int, operation: str, params: dict) -> dict:
        df = self._require_frame(dataset_id)
        handler = OPERATIONS.get(operation)
        if handler is None:
            raise ValidationError(
                f"Operation '{operation}' không hợp lệ. Cho phép: {', '.join(OPERATIONS)}"
            )
        result = handler(df, params or {})
        logger.info("[DataAnalysis] user=%s dataset=%s op=%s", self.user.id, dataset_id, operation)
        return {"operation": operation, "result": result}

    def chart(self, dataset_id: int, kind: str, labels_col: str, values_col: str) -> dict:
        """Chart Plotly → trả JSON spec — frontend (plotly.js) render, backend không cần browser."""
        import plotly.graph_objects as go

        df = self._require_frame(dataset_id)
        if labels_col not in df.columns or values_col not in df.columns:
            raise ValidationError(f"Cần cột tồn tại. Hiện có: {list(df.columns)}")
        top = df.head(50)
        if kind == "line":
            fig = go.Figure(go.Scatter(x=top[labels_col].astype(str), y=top[values_col], mode="lines+markers"))
        elif kind == "bar":
            fig = go.Figure(go.Bar(x=top[labels_col].astype(str), y=top[values_col]))
        else:
            raise ValidationError("kind chỉ hỗ trợ: bar / line")
        fig.update_layout(title=f"{values_col} theo {labels_col}", template="plotly_dark")
        # fig.to_json(): plotly tự convert numpy → JSON-safe (to_plotly_json giữ numpy array sẽ làm FastAPI gãy)
        import json as _json
        return {"kind": kind, "plotly_json": _json.loads(fig.to_json())}


def jsonable(df: pd.DataFrame) -> list[dict]:
    """DataFrame → list[dict] JSON-thân thiện (NaN → None, Timestamp → str)."""
    import math
    rows = []
    for record in df.to_dict(orient="records"):
        clean = {}
        for k, v in record.items():
            if v is None or (isinstance(v, float) and math.isnan(v)):
                clean[str(k)] = None
            elif hasattr(v, "isoformat"):
                clean[str(k)] = v.isoformat()
            elif isinstance(v, (int, float, str, bool)):
                clean[str(k)] = v
            else:
                clean[str(k)] = str(v)
        rows.append(clean)
    return rows
