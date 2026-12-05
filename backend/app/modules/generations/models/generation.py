import enum
import uuid

from sqlalchemy import BigInteger, CheckConstraint, Enum, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.core.base_models import Base, TimestampMixin, UUIDv7PKMixin


class GenerationStatus(enum.StrEnum):
    PENDING = "pending"
    DONE = "done"
    FAILED = "failed"


class Generation(UUIDv7PKMixin, TimestampMixin, Base):
    __tablename__ = "generation"
    __table_args__ = (CheckConstraint("cost > 0", name="cost_positive"),)
    # updated_at ставит БД при UPDATE; без eager_defaults SQLAlchemy попытается догрузить его
    # отдельным ленивым запросом, а в async это ошибка. С ним значение придёт через RETURNING.
    __mapper_args__ = {"eager_defaults": True}

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("account.user_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    status: Mapped[GenerationStatus] = mapped_column(
        Enum(
            GenerationStatus,
            name="generation_status",
            native_enum=False,
            create_constraint=True,
            length=16,
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=False,
        default=GenerationStatus.PENDING,
        server_default=GenerationStatus.PENDING.value,
    )
    # Сколько списали при создании: возвращаем ровно эту сумму, даже если цена потом изменится
    cost: Mapped[int] = mapped_column(BigInteger, nullable=False)
