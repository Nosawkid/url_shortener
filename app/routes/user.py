from fastapi import APIRouter,Depends
from app.helpers.auth import get_current_user

router = APIRouter(prefix="/users",tags=["User"])


@router.get("/me")
def show_current_user(user = Depends(get_current_user)):
    return {"user":user}