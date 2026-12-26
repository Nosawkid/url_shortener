from fastapi import APIRouter, Depends,HTTPException,status,Request
from app.schemas.auth import UserIn, UserOut,LoginIn,LoginOut
from sqlalchemy.orm import Session 
from app.database import get_db
from app.models.users import Users
from app.helpers.auth import hash_password,authenticate_user, create_access_token
from config import SECRET_KEY_EXPIRY_MINUTES
from datetime import timedelta
from sqlalchemy.exc import IntegrityError
from fastapi.security import OAuth2PasswordRequestForm
from app.limiter import limiter

router = APIRouter(prefix="/auth",tags=["Auth"])


@router.post("/register",response_model=UserOut,status_code=status.HTTP_201_CREATED)
@limiter.limit("5/minute")
def register_user(request:Request,user:UserIn,db: Session = Depends(get_db)):
    """Register route for a new user"""
    db_user = db.query(Users).filter(user.email.strip().lower() == Users.email).first()
    if db_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User Already registered",
        )
    hashed_password = hash_password(user.password)
    new_user = Users(name=user.name,email=user.email.strip().lower(),hashed_password=hashed_password)
    try:
        db.add(new_user)
        db.flush()


        

        db.commit()
        db.refresh(new_user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User is already registered"
        )
    except Exception:
        db.rollback()
        raise
    return {
        "status":True,
        "name": new_user.name,
        "email":new_user.email
    }


@router.post("/login",response_model=LoginOut)
@limiter.limit("5/minute")
def login_user(request:Request,form_data:OAuth2PasswordRequestForm = Depends(), db:Session = Depends(get_db)):
    email = form_data.username.strip().lower()
    password = form_data.password
    user = authenticate_user(db,email,password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized access",
            headers={"WWW-Authenticate":"Bearer"}
        )
    access_token_expires = timedelta(minutes=float(SECRET_KEY_EXPIRY_MINUTES))
    access_token = create_access_token(
        data={"sub":user.email},
        expires_delta=access_token_expires
    )

    return {
        "status":True,
        "access_token": access_token,
        "token_type":"Bearer"
    }

    
    