"""Gom mọi repository — import gọn từ một chỗ."""
from .category_repository import CategoryRepository
from .document_repository import DocumentRepository
from .order_repository import OrderRepository
from .product_repository import ProductRepository
from .user_repository import UserRepository

__all__ = ["CategoryRepository", "DocumentRepository", "OrderRepository", "ProductRepository", "UserRepository"]
