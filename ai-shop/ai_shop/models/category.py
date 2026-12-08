"""Bảng danh mục sản phẩm."""
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core.database import Base

DEFAULT_CATEGORIES = ("Điện tử", "Gia dụng", "Thời trang", "Sách")


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, index=True)

    products: Mapped[list["Product"]] = relationship(back_populates="category_rel")
