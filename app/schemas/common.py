from pydantic import BaseModel



class User(BaseModel):
    id:str
    name: str 
    email: str 
    created_at: str 
    current_plan: str
    pass