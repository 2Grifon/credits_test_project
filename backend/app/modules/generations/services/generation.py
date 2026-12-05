import uuid
from typing import Annotated

from fastapi import Depends
from sqlalchemy import insert, select

from app.core.db import SessionDep
from app.core.exceptions import ConflictException, NotFoundException
from app.modules.billing.models import OperationType
from app.modules.billing.services import BillingServiceDep
from app.modules.generations.models import Generation, GenerationStatus

GENERATION_COST = 10


class GenerationService:
    # FastAPI кэширует зависимости в пределах запроса: BillingService получает ту же сессию,
    # поэтому всё, что делают оба сервиса, попадает в одну транзакцию
    def __init__(self, session: SessionDep, billing: BillingServiceDep) -> None:
        self.session = session
        self.billing = billing

    async def create(self, user_id: uuid.UUID) -> tuple[Generation, int]:
        """Списывает GENERATION_COST и создаёт задачу pending. Не хватает кредитов — 402."""
        # Сначала списание: если денег нет, генерация даже не создаётся
        balance = await self.billing.withdraw(user_id, GENERATION_COST)
        generation = await self.session.scalar(
            insert(Generation).values(user_id=user_id, cost=GENERATION_COST).returning(Generation)
        )
        await self.billing.add_operation(
            user_id, OperationType.CHARGE, -GENERATION_COST, generation.id
        )
        await self.session.commit()
        return generation, balance

    async def complete(self, generation_id: uuid.UUID, ok: bool) -> Generation:
        """Результат от провайдера. Повтор с тем же результатом ничего не меняет."""
        # FOR UPDATE: параллельные complete для одной задачи выполняются строго по очереди.
        # Второй дождётся коммита первого и увидит уже новый статус.
        generation = await self.session.scalar(
            select(Generation).where(Generation.id == generation_id).with_for_update()
        )
        if generation is None:
            raise NotFoundException(f"Generation '{generation_id}' not found")

        target = GenerationStatus.DONE if ok else GenerationStatus.FAILED

        if generation.status == target:
            # Повтор того же результата: ничего не меняем, кредиты повторно не возвращаем
            await self.session.commit()  # снимаем блокировку
            return generation

        if generation.status != GenerationStatus.PENDING:
            raise ConflictException(
                f"Generation '{generation_id}' is already {generation.status}, "
                f"cannot change it to {target}"
            )

        generation.status = target
        if not ok:
            # Возврат ровно той суммы, что списали. Второй возврат за ту же генерацию
            # дополнительно запрещён UNIQUE (generation_id, type) в журнале.
            await self.billing.add_operation(
                generation.user_id, OperationType.REFUND, generation.cost, generation.id
            )
            await self.billing.deposit(generation.user_id, generation.cost)

        await self.session.commit()
        return generation


GenerationServiceDep = Annotated[GenerationService, Depends(GenerationService)]
