import uuid

from httpx import AsyncClient, Response


def new_user() -> str:
    return str(uuid.uuid4())


async def topup(
    client: AsyncClient, user_id: str, amount: int, payment_id: str | None = None
) -> Response:
    return await client.post(
        "/topup",
        json={
            "user_id": user_id,
            "payment_id": payment_id or str(uuid.uuid4()),
            "amount": amount,
        },
    )


async def create_generation(client: AsyncClient, user_id: str) -> Response:
    return await client.post("/generations", json={"user_id": user_id})


async def complete(client: AsyncClient, generation_id: str, ok: bool) -> Response:
    return await client.post(f"/generations/{generation_id}/complete", json={"ok": ok})


async def get_balance(client: AsyncClient, user_id: str) -> dict:
    response = await client.get("/balance", params={"user_id": user_id})
    assert response.status_code == 200
    data = response.json()
    # Инвариант журнала: сумма всех операций всегда равна балансу
    assert sum(op["amount"] for op in data["operations"]) == data["balance"]
    return data
