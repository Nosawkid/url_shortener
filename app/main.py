from fastapi import FastAPI
from app.routes.auth import router as auth_router
from app.routes.user import router as user_router
from app.routes.urls import router as url_router
from app.routes.urls import redirect_router


app = FastAPI()


@app.get("/health")
def health() -> None:
    return {"status":"OK"}

app.include_router(auth_router)
app.include_router(user_router)
app.include_router(url_router)
app.include_router(redirect_router)