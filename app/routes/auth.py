from fastapi import APIRouter, Depends,HTTPException,status
from app.schemas.auth import UserIn, UserOut
from sqlalchemy.orm import Session 
from app.database import get_db
from app.models.users import Users
from app.helpers.auth import hash_password

router = APIRouter(prefix="/auth",tags=["Auth"])


@router.post("/register",response_model=UserOut)
async def register_user(user:UserIn,db: Session = Depends(get_db)):
    """Register route for a new user"""
    db_user = db.query(Users).filter(user.email == Users.email).first()
    if db_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User Already registered",
        )
    hashed_password = hash_password(user.password)
    new_user = Users(name=user.name,email=user.email,hashed_password=hashed_password)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return {
        "status":True,
        "name": new_user.name,
        "email":new_user.email
    }
    
    