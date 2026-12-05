from fastapi import FastAPI

from app.modules.billing.routes import billing_router

app = FastAPI(title="Credits & generations service")

app.include_router(billing_router)


@app.get("/health", tags=["service"])
async def health() -> dict[str, str]:
    return {"status": "ok"}
