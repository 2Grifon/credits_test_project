import asyncio
from collections import Counter

import pytest
from httpx import AsyncClient

from tests.helpers import get_balance, new_user, topup


async def test_topup_credits_balance(client: AsyncClient) -> None:
    user = new_user()

    response = await topup(client, user, 100)

    assert response.status_code == 201
    assert response.json()["balance"] == 100
    assert response.json()["operation"]["type"] == "topup"


async def test_repeated_payment_id_does_not_credit_twice(client: AsyncClient) -> None:
    """Сценарий из задания: повтор с тем же payment_id не зачисляет кредиты второй раз."""
    user = new_user()
    first = await topup(client, user, 100, payment_id="pay-1")

    repeat = await topup(client, user, 100, payment_id="pay-1")

    assert first.status_code == 201
    assert repeat.status_code == 200
    assert repeat.json()["operation"]["id"] == first.json()["operation"]["id"]
    balance = await get_balance(client, user)
    assert balance["balance"] == 100
    assert len(balance["operations"]) == 1


async def test_same_payment_id_with_other_amount_is_conflict(client: AsyncClient) -> None:
    user = new_user()
    await topup(client, user, 100, payment_id="pay-1")

    response = await topup(client, user, 5, payment_id="pay-1")

    assert response.status_code == 409
    assert (await get_balance(client, user))["balance"] == 100


async def test_same_payment_id_for_other_user_is_conflict(client: AsyncClient) -> None:
    await topup(client, new_user(), 100, payment_id="pay-1")

    other_user = new_user()
    response = await topup(client, other_user, 100, payment_id="pay-1")

    assert response.status_code == 409
    assert (await get_balance(client, other_user))["balance"] == 0


@pytest.mark.parametrize("amount", [0, -5, 1_000_000_001])
async def test_invalid_amount_is_422(client: AsyncClient, amount: int) -> None:
    user = new_user()

    response = await topup(client, user, amount)

    assert response.status_code == 422
    assert (await get_balance(client, user))["balance"] == 0


async def test_parallel_requests_with_same_payment_id_credit_once(client: AsyncClient) -> None:
    user = new_user()

    responses = await asyncio.gather(
        *[topup(client, user, 30, payment_id="pay-race") for _ in range(20)]
    )

    assert Counter(r.status_code for r in responses) == {201: 1, 200: 19}
    assert (await get_balance(client, user))["balance"] == 30


async def test_parallel_first_topups_of_new_user(client: AsyncClient) -> None:
    """Счёт создаётся при первом пополнении: параллельные первые пополнения не мешают друг другу."""
    user = new_user()

    responses = await asyncio.gather(*[topup(client, user, 5) for _ in range(20)])

    assert all(r.status_code == 201 for r in responses)
    assert (await get_balance(client, user))["balance"] == 100
