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

    # Пользователей как сущности в задании нет, поэтому user_id и есть ключ счёта
    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    balance: Mapped[int] = mapped_column(BigInteger, nullable=False, server_default="0")
