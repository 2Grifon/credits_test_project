import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, StrictBool

from app.modules.billing.schemas import UserId
from app.modules.generations.models import GenerationStatus


class GenerationCreateRequest(BaseModel):
    user_id: UserId


class GenerationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    status: GenerationStatus
    cost: int = Field(description="Сколько кредитов списано за генерацию.")
    created_at: datetime
    updated_at: datetime


class GenerationCreateResponse(BaseModel):
    generation: GenerationRead
    balance: int = Field(description="Баланс после списания.")


class GenerationCompleteRequest(BaseModel):
    # StrictBool: принимаем только true/false, без приведения "yes"/1 к bool
    ok: StrictBool = Field(
        description="true — генерация успешна, false — ошибка, кредиты вернутся."
    )
