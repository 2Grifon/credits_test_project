import asyncio
import uuid
from collections import Counter

import pytest
from httpx import AsyncClient

from tests.helpers import complete, create_generation, get_balance, new_user, topup


async def _user_with_generation(client: AsyncClient, credits: int = 100) -> tuple[str, str]:
    user = new_user()
    await topup(client, user, credits)
    response = await create_generation(client, user)
    assert response.status_code == 201
    return user, response.json()["generation"]["id"]


async def test_create_generation_charges_10_credits(client: AsyncClient) -> None:
    user = new_user()
    await topup(client, user, 100)

    response = await create_generation(client, user)

    assert response.status_code == 201
    assert response.json()["generation"]["status"] == "pending"
    assert response.json()["balance"] == 90
    operations = (await get_balance(client, user))["operations"]
    assert operations[0]["type"] == "charge"
    assert operations[0]["amount"] == -10


# --- Сценарий 1: недостаток кредитов


async def test_not_enough_credits_is_402(client: AsyncClient) -> None:
    user = new_user()
    await topup(client, user, 15)
    assert (await create_generation(client, user)).status_code == 201

    response = await create_generation(client, user)

    assert response.status_code == 402
    balance = await get_balance(client, user)
    assert balance["balance"] == 5
    # Неудачная попытка не оставляет следов: ни списания, ни генерации
    assert [op["type"] for op in balance["operations"]] == ["charge", "topup"]


async def test_user_without_account_gets_402(client: AsyncClient) -> None:
    response = await create_generation(client, new_user())

    assert response.status_code == 402


# --- Сценарий 3: возврат при ошибке


async def test_ok_true_marks_done_without_refund(client: AsyncClient) -> None:
    user, generation_id = await _user_with_generation(client)

    response = await complete(client, generation_id, ok=True)

    assert response.status_code == 200
    assert response.json()["status"] == "done"
    assert (await get_balance(client, user))["balance"] == 90


async def test_ok_false_marks_failed_and_refunds(client: AsyncClient) -> None:
    user, generation_id = await _user_with_generation(client)

    response = await complete(client, generation_id, ok=False)

    assert response.status_code == 200
    assert response.json()["status"] == "failed"
    balance = await get_balance(client, user)
    assert balance["balance"] == 100
    assert balance["operations"][0]["type"] == "refund"
    assert balance["operations"][0]["amount"] == 10
    assert balance["operations"][0]["generation_id"] == generation_id


# --- Сценарий 4: повторный complete


@pytest.mark.parametrize(("ok", "expected_balance"), [(True, 90), (False, 100)])
async def test_repeated_complete_with_same_result_changes_nothing(
    client: AsyncClient, ok: bool, expected_balance: int
) -> None:
    user, generation_id = await _user_with_generation(client)
    first = await complete(client, generation_id, ok=ok)

    repeat = await complete(client, generation_id, ok=ok)

    assert repeat.status_code == 200
    assert repeat.json() == first.json()
    balance = await get_balance(client, user)
    assert balance["balance"] == expected_balance  # при ok=false кредиты не вернулись второй раз
    assert sum(op["type"] == "refund" for op in balance["operations"]) == (0 if ok else 1)


@pytest.mark.parametrize("first_ok", [True, False])
async def test_complete_with_other_result_is_409(client: AsyncClient, first_ok: bool) -> None:
    user, generation_id = await _user_with_generation(client)
    await complete(client, generation_id, ok=first_ok)
    balance_before = (await get_balance(client, user))["balance"]

    response = await complete(client, generation_id, ok=not first_ok)

    assert response.status_code == 409
    assert (await get_balance(client, user))["balance"] == balance_before


async def test_complete_unknown_generation_is_404(client: AsyncClient) -> None:
    response = await complete(client, str(uuid.uuid4()), ok=True)

    assert response.status_code == 404


@pytest.mark.parametrize("body", [{}, {"ok": "yes"}, {"ok": 1}, {"ok": None}])
async def test_complete_with_invalid_body_is_422(client: AsyncClient, body: dict) -> None:
    _, generation_id = await _user_with_generation(client)

    response = await client.post(f"/generations/{generation_id}/complete", json=body)

    assert response.status_code == 422


# --- Параллельные запросы (смысл имеют только на настоящем PostgreSQL)


async def test_parallel_charges_never_overspend(client: AsyncClient) -> None:
    """30 одновременных генераций при балансе 100: пройти должны ровно 10.

    Наивная версия "прочитать баланс, проверить, записать" здесь пропустит больше
    генераций, чем оплачено: параллельные запросы прочитают один и тот же баланс.
    """
    user = new_user()
    await topup(client, user, 100)

    responses = await asyncio.gather(*[create_generation(client, user) for _ in range(30)])

    assert Counter(r.status_code for r in responses) == {201: 10, 402: 20}
    balance = await get_balance(client, user)
    assert balance["balance"] == 0
    assert sum(op["type"] == "charge" for op in balance["operations"]) == 10


async def test_parallel_failed_completes_refund_once(client: AsyncClient) -> None:
    user, generation_id = await _user_with_generation(client)

    responses = await asyncio.gather(
        *[complete(client, generation_id, ok=False) for _ in range(20)]
    )

    assert all(r.status_code == 200 for r in responses)
    balance = await get_balance(client, user)
    assert balance["balance"] == 100
    assert sum(op["type"] == "refund" for op in balance["operations"]) == 1


async def test_parallel_completes_with_different_results(client: AsyncClient) -> None:
    """Одновременно приходят и ok=true, и ok=false: побеждает первый, остальные получают
    200 (тот же результат) или 409 (другой). Баланс соответствует победителю."""
    user, generation_id = await _user_with_generation(client)

    responses = await asyncio.gather(
        *[complete(client, generation_id, ok=i % 2 == 0) for i in range(20)]
    )

    assert {r.status_code for r in responses} == {200, 409}
    final_status = next(r for r in responses if r.status_code == 200).json()["status"]
    assert all(r.json()["status"] == final_status for r in responses if r.status_code == 200)
    expected_balance = 100 if final_status == "failed" else 90
    assert (await get_balance(client, user))["balance"] == expected_balance
