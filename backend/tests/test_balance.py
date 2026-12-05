from httpx import AsyncClient

from tests.helpers import get_balance, new_user, topup


async def test_unknown_user_has_zero_balance(client: AsyncClient) -> None:
    balance = await get_balance(client, new_user())

    assert balance["balance"] == 0
    assert balance["operations"] == []


async def test_operations_newest_first_and_limit(client: AsyncClient) -> None:
    user = new_user()
    for i in range(3):
        await topup(client, user, 10, payment_id=f"pay-{i}")

    balance = await get_balance(client, user)
    limited = await client.get("/balance", params={"user_id": user, "limit": 2})

    assert balance["balance"] == 30
    assert [op["payment_id"] for op in balance["operations"]] == ["pay-2", "pay-1", "pay-0"]
    assert len(limited.json()["operations"]) == 2


async def test_invalid_user_id_is_422(client: AsyncClient) -> None:
    response = await client.get("/balance", params={"user_id": "42"})

    assert response.status_code == 422
