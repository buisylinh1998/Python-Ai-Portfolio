"""Expense Tracker — project xuyên suốt Python → AI Engineer.

Cấu trúc phân tầng (mở rộng từ 3 tầng ban đầu, theo Yêu-cầu-dự-án.md):
    api/          mặt tiền HTTP (routers)
    services/     nghiệp vụ
    repositories/ truy vấn database
    models/       bảng database (SQLAlchemy)
    schemas/      hợp đồng JSON vào/ra (Pydantic)
    core/         config, database, security
"""
__version__ = "0.6.0"
