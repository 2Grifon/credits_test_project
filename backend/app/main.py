from fastapi import FastAPI

app = FastAPI(title="Credits & generations service")


@app.get("/health", tags=["service"])
async def health() -> dict[str, str]:
    return {"status": "ok"}
