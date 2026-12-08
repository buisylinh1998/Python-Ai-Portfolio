import datetime

from pydantic import BaseModel, ConfigDict, Field


class ExpenseCreate(BaseModel):
    """Body cho POST (tạo) và PUT (cập nhật đủ amount + category)."""

    amount: float = Field(gt=0, description="Số tiền VND — phải > 0")
    category: str = Field(min_length=1, max_length=50, examples=["food"])
    note: str = Field(default="", max_length=255)
    payment_method: str = Field(default="", max_length=50, examples=["chuyen khoan"])
    # Dùng "datetime.date" (không import thẳng `date`) vì field tên `date`:
    # trong class body Python gán giá trị TRƯỚC khi đọc annotation → tên `date`
    # tạm thời là FieldInfo → `date | None` sẽ lỗi. Full-path tránh được trap này.
    date: datetime.date | None = Field(default=None, description='"YYYY-MM-DD" — bỏ trống = hôm nay')


class ExpenseUpdate(BaseModel):
    """Body cho PATCH — mọi trường tuỳ chọn, chỉ gửi trường muốn sửa."""

    amount: float | None = Field(default=None, gt=0)
    category: str | None = Field(default=None, min_length=1, max_length=50)
    note: str | None = Field(default=None, max_length=255)
    payment_method: str | None = Field(default=None, max_length=50)
    date: datetime.date | None = None


class ExpenseOut(BaseModel):
    """JSON trả ra. from_attributes → đọc thẳng từ object Expense (ORM)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    amount: float
    category: str          # Expense.category là @property trả tên danh mục
    note: str
    payment_method: str
    date: datetime.date


class ExpensePage(BaseModel):
    """Kết quả phân trang (bài 34) — client cần biết tổng để vẽ số trang."""

    items: list[ExpenseOut]
    total: int
    limit: int
    offset: int
