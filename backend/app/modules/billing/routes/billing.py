from typing import Annotated

from fastapi import APIRouter, Query, Response, status

from app.modules.billing.schemas import BalanceResponse, TopupRequest, TopupResponse, UserId
from app.modules.billing.services import BillingServiceDep

router = APIRouter(tags=["billing"])


@router.post(
    "/topup",
    status_code=status.HTTP_201_CREATED,
    responses={
        200: {"description": "Повтор: этот payment_id уже обработан, кредиты не зачислены"},
        409: {"description": "payment_id уже использован с другим user_id или amount"},
        422: {"description": "Невалидные данные, например amount <= 0"},
    },
)
async def topup(
    payload: TopupRequest,
    service: BillingServiceDep,
    response: Response,
) -> TopupResponse:
    result = await service.topup(payload.user_id, payload.payment_id, payload.amount)
    if not result.created:
        response.status_code = status.HTTP_200_OK
    return TopupResponse(operation=result.operation, balance=result.balance)


@router.get("/balance")
async def get_balance(
    user_id: Annotated[UserId, Query()],
    service: BillingServiceDep,
    limit: Annotated[int, Query(ge=1, le=500, description="Сколько последних операций")] = 100,
) -> BalanceResponse:
    balance, operations = await service.get_balance(user_id, limit)
    return BalanceResponse(user_id=user_id, balance=balance, operations=operations)
