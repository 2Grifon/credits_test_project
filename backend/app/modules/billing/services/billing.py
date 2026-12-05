import uuid
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends
from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert

from app.core.db import SessionDep
from app.core.exceptions import ConflictException, PaymentRequiredException
from app.modules.billing.models import Account, Operation, OperationType


@dataclass(frozen=True)
class TopupResult:
    operation: Operation
    balance: int
    created: bool  # False — повтор уже обработанного payment_id


class BillingService:
    def __init__(self, session: SessionDep) -> None:
        self.session = session

    async def topup(self, user_id: uuid.UUID, payment_id: str, amount: int) -> TopupResult:
        """Пополнение. Идемпотентно по payment_id, всё в одной транзакции."""
        # 1. Счёт создаётся при первом пополнении. ON CONFLICT DO NOTHING вместо
        #    "SELECT, потом INSERT": два параллельных первых пополнения не столкнутся.
        await self.session.execute(insert(Account).values(user_id=user_id).on_conflict_do_nothing())

        # 2. Запись в журнал. Если payment_id уже есть, вставки не будет и RETURNING
        #    вернёт пусто. Параллельный запрос с тем же payment_id ждёт на уникальном
        #    индексе, пока первый не закоммитит, и тоже получает "уже есть".
        operation = await self.session.scalar(
            insert(Operation)
            .values(
                user_id=user_id,
                type=OperationType.TOPUP,
                amount=amount,
                payment_id=payment_id,
            )
            .on_conflict_do_nothing(index_elements=[Operation.payment_id])
            .returning(Operation)
        )

        if operation is None:
            return await self._replay_topup(user_id, payment_id, amount)

        balance = await self.deposit(user_id, amount)
        await self.session.commit()
        return TopupResult(operation=operation, balance=balance, created=True)

    async def _replay_topup(self, user_id: uuid.UUID, payment_id: str, amount: int) -> TopupResult:
        existing = await self.session.scalar(
            select(Operation).where(Operation.payment_id == payment_id)
        )
        # Тот же payment_id, но другие данные — это не повтор, а ошибка клиента
        if existing.user_id != user_id or existing.amount != amount:
            raise ConflictException(
                f"Payment '{payment_id}' was already processed with different user_id or amount"
            )
        balance = await self._get_balance(user_id)
        await self.session.commit()
        return TopupResult(operation=existing, balance=balance, created=False)

    # Примитивы ниже не коммитят: их вызывает другой сервис (generations) внутри своей
    # транзакции, чтобы движение денег и смена статуса генерации прошли атомарно.

    async def withdraw(self, user_id: uuid.UUID, amount: int) -> int:
        """Списывает amount, если хватает. Возвращает новый баланс, иначе 402.

        Проверка и списание — один UPDATE с условием в WHERE, а не "прочитать, сравнить,
        записать". UPDATE блокирует строку счёта: параллельный запрос ждёт, а после коммита
        первого Postgres перепроверяет balance >= amount уже на новом значении.
        Поэтому два одновременных списания не уведут баланс в минус.
        """
        balance = await self.session.scalar(
            update(Account)
            .where(Account.user_id == user_id, Account.balance >= amount)
            .values(balance=Account.balance - amount)
            .returning(Account.balance)
        )
        if balance is None:  # нет счёта или не хватает кредитов
            raise PaymentRequiredException()
        return balance

    async def deposit(self, user_id: uuid.UUID, amount: int) -> int:
        """Зачисляет amount атомарно в самой БД, без чтения баланса в Python."""
        return await self.session.scalar(
            update(Account)
            .where(Account.user_id == user_id)
            .values(balance=Account.balance + amount)
            .returning(Account.balance)
        )

    async def add_operation(
        self,
        user_id: uuid.UUID,
        type_: OperationType,
        amount: int,
        generation_id: uuid.UUID,
    ) -> Operation:
        """Запись о списании или возврате за генерацию в журнал."""
        return await self.session.scalar(
            insert(Operation)
            .values(user_id=user_id, type=type_, amount=amount, generation_id=generation_id)
            .returning(Operation)
        )

    async def get_balance(self, user_id: uuid.UUID, limit: int) -> tuple[int, list[Operation]]:
        """Баланс и последние операции. Нет счёта — баланс 0 и пустой список."""
        balance = await self._get_balance(user_id)
        operations = await self.session.scalars(
            select(Operation)
            .where(Operation.user_id == user_id)
            # UUIDv7 упорядочен по времени создания, отдельная сортировка по created_at не нужна
            .order_by(Operation.id.desc())
            .limit(limit)
        )
        return balance, list(operations)

    async def _get_balance(self, user_id: uuid.UUID) -> int:
        balance = await self.session.scalar(
            select(Account.balance).where(Account.user_id == user_id)
        )
        return balance or 0


BillingServiceDep = Annotated[BillingService, Depends(BillingService)]
