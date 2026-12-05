import uuid

from fastapi import APIRouter, status

from app.modules.generations.schemas import (
    GenerationCompleteRequest,
    GenerationCreateRequest,
    GenerationCreateResponse,
    GenerationRead,
)
from app.modules.generations.services import GenerationServiceDep

router = APIRouter(prefix="/generations", tags=["generations"])


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    responses={402: {"description": "Не хватает кредитов (или у пользователя нет счёта)"}},
)
async def create_generation(
    payload: GenerationCreateRequest,
    service: GenerationServiceDep,
) -> GenerationCreateResponse:
    generation, balance = await service.create(payload.user_id)
    return GenerationCreateResponse(generation=generation, balance=balance)


@router.post(
    "/{generation_id}/complete",
    responses={
        404: {"description": "Генерация не найдена"},
        409: {"description": "Генерация уже завершена с другим результатом"},
    },
)
async def complete_generation(
    generation_id: uuid.UUID,
    payload: GenerationCompleteRequest,
    service: GenerationServiceDep,
) -> GenerationRead:
    """Результат от провайдера. Повторный вызов с тем же ok ничего не меняет и отвечает 200."""
    return await service.complete(generation_id, payload.ok)
