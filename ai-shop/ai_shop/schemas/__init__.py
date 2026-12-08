"""Gom mọi schema — import gọn từ một chỗ."""
from .ai import AgentAnswer, AskRequest, ChatRequest, DocSearchResponse, DocSearchItem
from .order import OrderCreate, OrderCreateItem, OrderOut
from .product import ProductCreate, ProductOut, ProductPage, ProductUpdate
from .stats import RevenuePoint, StatsResponse, TopProduct
from .user import Token, UserCreate, UserOut

__all__ = [
    "AgentAnswer", "AskRequest", "ChatRequest", "DocSearchResponse", "DocSearchItem",
    "OrderCreate", "OrderCreateItem", "OrderOut",
    "ProductCreate", "ProductOut", "ProductPage", "ProductUpdate",
    "RevenuePoint", "StatsResponse", "TopProduct",
    "Token", "UserCreate", "UserOut",
]
