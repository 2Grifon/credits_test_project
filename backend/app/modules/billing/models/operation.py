import enum
import uuid

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Enum,
    ForeignKey,
    Identity,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.base_models import Base, CreatedAtMixin


class OperationType(enum.StrEnum):
    TOPUP = "topup"  # пополнение, amount > 0
    CHARGE = "charge"  # списание за генерацию, amount < 0
    REFUND = "refund"  # возврат за неудачную генерацию, amount > 0


class Operation(CreatedAtMixin, Base):
    """Журнал движения кредитов. Записи только добавляются, не меняются.

    amount хранится со знаком, поэтому сумма всех операций пользователя = его баланс.
    """

    __tablename__ = "operation"
    __table_args__ = (
        # Одна генерация — максимум одно списание и один возврат.
        # Именно это ограничение не даёт вернуть кредиты дважды.
        UniqueConstraint("generation_id", "type"),
        CheckConstraint(
            "(type = 'topup' AND amount > 0)"
            " OR (type = 'charge' AND amount < 0)"
            " OR (type = 'refund' AND amount > 0)",
            name="amount_sign_matches_type",
        ),
        # У пополнения есть payment_id и нет generation_id, у остальных — наоборот
        CheckConstraint(
            "(type = 'topup') = (payment_id IS NOT NULL)", name="payment_id_only_for_topup"
        ),
        CheckConstraint(
            "(type = 'topup') = (generation_id IS NULL)", name="generation_id_not_for_topup"
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("account.user_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    type: Mapped[OperationType] = mapped_column(
        # VARCHAR + CHECK вместо нативного ENUM Postgres: проще менять в миграциях
        Enum(
            OperationType,
            name="operation_type",
            native_enum=False,
            create_constraint=True,
            length=16,
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=False,
    )
    amount: Mapped[int] = mapped_column(BigInteger, nullable=False)

    # Идемпотентность пополнений: повтор с тем же payment_id упрётся в UNIQUE
    payment_id: Mapped[str | None] = mapped_column(String(255), unique=True)
    generation_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("generation.id", ondelete="RESTRICT"),
    )
