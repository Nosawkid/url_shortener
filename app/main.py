from fastapi import FastAPI
from app.routes.auth import router as auth_router
from app.routes.user import router as user_router
from app.routes.urls import router as url_router
from app.routes.urls import redirect_router
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from app.limiter import limiter



app = FastAPI()
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded,_rate_limit_exceeded_handler)


@app.get("/health")
def health() -> None:
    return {"status":"OK"}

app.include_router(auth_router)
app.include_router(user_router)
app.include_router(url_router)
app.include_router(redirect_router)