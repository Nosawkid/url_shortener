from pydantic import BaseModel,EmailStr

class UserIn(BaseModel):
    name:str
    email:EmailStr
    password:str


class UserOut(BaseModel):
    status: bool
    name: str
    email: EmailStr

class LoginIn(BaseModel):
    email:EmailStr
    password:str

class LoginOut(BaseModel):
    status: bool
    access_token: str
    token_type:str