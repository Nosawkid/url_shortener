from pydantic import BaseModel,EmailStr

class UserIn(BaseModel):
    name:str
    email:EmailStr
    password:str


class UserOut(BaseModel):
    status: bool
    name: str
    email: EmailStr
