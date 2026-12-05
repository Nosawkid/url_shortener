from fastapi import FastAPI
from app.routes.auth import router as user_router

app = FastAPI()


@app.get("/health")
def health() -> None:
    return {"status":"OK"}

app.include_router(user_router)