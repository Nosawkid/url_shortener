from typing import Annotated

from sqlalchemy.orm import Session
from app.models.urls import URL
from app.schemas.urls import URLIn
from fastapi import APIRouter, Depends,HTTPException
from sqlalchemy.exc import IntegrityError
from app.helpers.urls import generate_random_slug
from app.helpers.auth import get_current_user
from app.schemas.common import User
from app.database import get_db


router = APIRouter(prefix="/urls",tags=["URL"])

CurrentUser = Annotated[User,Depends(get_current_user)]



@router.post("/",)
def create_slug(data:URLIn,user: User = Depends(get_current_user),db:Session= Depends(get_db)):
    max_retries = 5
    for _ in range(max_retries):
        slug = generate_random_slug(7)
        new_url = URL(original_link = data.original_link,slug = slug, created_by = user["id"],is_custom = False,is_active = True)
        db.add(new_url)
        try:
            db.commit()
            db.refresh(new_url)
            return {
                "status":True,
                "short_url": f"http://localhost:8000/{new_url.slug}"
            }
        except IntegrityError:
            db.rollback()

    raise HTTPException(
        status_code=500,
        detail="Could not generate a unique URL, please try again after some time"
    )
    
    



@router.get("/")
def get_urls(user: CurrentUser):
    return {"status":"OK"}
  