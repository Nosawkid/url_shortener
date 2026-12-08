from pwdlib import PasswordHash
from config import PEPPER_SECRET
from sqlalchemy.orm import Session
from app.models.users import Users
from datetime import datetime, timedelta, timezone
from typing import Optional
from config import SECRET_KEY_EXPIRY_MINUTES,JWT_SECRET,JWT_ALGORITHM
import jwt
from jwt import PyJWTError
from fastapi import HTTPException,status,Depends
from fastapi.security import OAuth2PasswordBearer
from app.database import get_db
from app.models.plans import Plans

password_hash = PasswordHash.recommended()
oauth2_scheme = OAuth2PasswordBearer("/auth/login")



def hash_password(password:str):
    """Hashes the plain password using argon2 with pepper and
       return the hashed password to be stored in the db"""


    if not PEPPER_SECRET:
        raise ValueError("Pepper not set")

    password_with_pepper = password + PEPPER_SECRET
    return password_hash.hash(password_with_pepper)


def verify_password(plain_password:str,hashed_password:str) -> bool:
    if not PEPPER_SECRET:
        raise ValueError("Pepper not set")
    password_with_pepper = plain_password + PEPPER_SECRET
    return password_hash.verify(password_with_pepper,hashed_password)

def get_user(db:Session, email:str):
    """Get user from database"""
    existing_user = db.query(Users).filter(email == Users.email).first()
    return existing_user

def authenticate_user(db:Session, email:str,password:str):
    user = get_user(db, email)
    if not user:
        return False

    if not verify_password(password,user.hashed_password):
        return False

    return user


def create_access_token(data:dict,expires_delta:Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expiry = datetime.now(timezone.utc) + expires_delta
    else:
        expiry = datetime.now(timezone.utc) + timedelta(minutes=SECRET_KEY_EXPIRY_MINUTES)

    to_encode.update({"exp":expiry})

    encoded_jwt = jwt.encode(to_encode,JWT_SECRET,JWT_ALGORITHM)

    return encoded_jwt


def get_current_user(token:str = Depends(oauth2_scheme),db:Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(token,JWT_SECRET,algorithms=[JWT_ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except PyJWTError:
        raise credentials_exception

    user = get_user(db,email)

    if user is None:
        raise credentials_exception

    plan = db.query(Plans).filter(Plans.id == user.subscriptions[-1].plan_id).first()


    return {
        "id": user.id,
        "name":user.name,
        "email":user.email,
        "created_at": user.created_at,
        "current_plan": plan.plan_name
    }


    