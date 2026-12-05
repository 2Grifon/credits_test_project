import uuid

from sqlalchemy import BigInteger, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.base_models import Base, TimestampMixin


class Account(TimestampMixin, Base):
    """Баланс пользователя. Создаётся при первом пополнении."""

    __tablename__ = "account"
    __table_args__ = (
        # Последняя линия защиты: даже при ошибке в коде баланс не уйдёт в минус
        CheckConstraint("balance >= 0", name="balance_non_negative"),
    )

    # Внешний id пользователя (UUID) из системы, которая владеет пользователями.
    # Сервис его не генерирует, а только принимает, поэтому server_default нет.
    user_id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    balance: Mapped[int] = mapped_column(BigInteger, nullable=False, server_default="0")
