from typing import Annotated
from app.models.clicks import Click
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from app.models.urls import URL
from app.schemas.urls import URLIn
from fastapi import APIRouter, Depends,HTTPException, Request
from sqlalchemy.exc import IntegrityError
from app.helpers.urls import generate_random_slug
from app.helpers.auth import get_current_user
from app.schemas.common import User
from app.database import get_db
from ua_parser import parse_user_agent


router = APIRouter(prefix="/urls",tags=["URL"])
redirect_router = APIRouter(tags=["Redirect"])

CurrentUser = Annotated[User,Depends(get_current_user)]
DB = Annotated[Session,Depends(get_db)]




@redirect_router.get("/{slug}")
def redirect_to_page(slug:str,db:DB, request: Request):
    url = db.query(URL).filter(
        URL.slug == slug,
        URL.is_active == True
    ).first()
    country_code = (
        request.headers.get("CF-IPCountry")
        or request.headers.get("CloudFront-Viewer-Country")
        or "Unknown"
    )
    user_agent = request.headers.get("user-agent","")
    parsed = parse_user_agent(user_agent)
    browser = parsed.family if parsed else "Unknown"
    ip_address = request.client.host
    click = Click(url_id = url.id,origin_country = country_code, ip_hash = ip_address,browser = browser)
    db.add(click)
    try:
        db.commit()
        db.refresh(click)
    except:
        db.rollback()
    if not url:
        raise HTTPException(
            status_code= 404,
            detail="Invalid Slug"
        )

    return RedirectResponse(
        url=(url.original_link),
        status_code=302
    )
    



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
  