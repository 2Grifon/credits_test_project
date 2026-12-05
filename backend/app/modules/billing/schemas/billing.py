import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from app.modules.billing.models import OperationType

UserId = Annotated[
    uuid.UUID,
    Field(description="Внешний id пользователя (UUID). Пользователями владеет другая система."),
]


class TopupRequest(BaseModel):
    user_id: UserId
    payment_id: str = Field(
        min_length=1,
        max_length=255,
        description="Id платежа в платёжной системе. Повтор с тем же payment_id не зачисляет "
        "кредиты второй раз.",
    )
    # Верхняя граница: без неё огромное число переполнит BIGINT в БД и даст 500 вместо 422
    amount: int = Field(
        gt=0, le=1_000_000_000, description="Сколько кредитов зачислить: от 1 до 10^9."
    )


class OperationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    type: OperationType
    amount: int = Field(description="Изменение баланса со знаком: +пополнение, −списание.")
    payment_id: str | None
    generation_id: uuid.UUID | None
    created_at: datetime


class TopupResponse(BaseModel):
    operation: OperationRead
    balance: int = Field(description="Баланс после операции.")


class BalanceResponse(BaseModel):
    user_id: uuid.UUID
    balance: int
    operations: list[OperationRead] = Field(description="Операции, новые сверху.")
