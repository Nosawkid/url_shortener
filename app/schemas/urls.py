
from pydantic import BaseModel,HttpUrl


class URLIn(BaseModel):
    original_link:HttpUrl


