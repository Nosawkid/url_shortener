from fastapi import APIRouter,Depends,Request
from app.helpers.auth import get_current_user
from app.limiter import limiter

router = APIRouter(prefix="/users",tags=["User"])


@router.get("/me")
@limiter.limit("5/minute")
def show_current_user(request:Request,user = Depends(get_current_user)):
    return {"user":user}