"""Alembic env — URL lấy từ settings (env var), metadata từ Base của app.

Mỗi giai đoạn thêm model mới: import module chứa model ở đây để metadata
thấy đủ bảng (vd G2: import omni_ai.chat.models).
"""
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from omni_ai.auth.models import User  # noqa: F401 — đăng ký bảng users vào metadata
from omni_ai.chat.models import Conversation, Message  # noqa: F401
from omni_ai.data_analysis.models import Dataset  # noqa: F401
from omni_ai.memory.models import UserFact, UserPreference  # noqa: F401
from omni_ai.rag.models import Document, DocumentChunk  # noqa: F401
from omni_ai.core.config import settings
from omni_ai.core.database import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# GHI ĐÈ url bằng settings — alembic luôn trỏ đúng DB của môi trường hiện tại
config.set_main_option("sqlalchemy.url", settings.database_url)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=settings.database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
