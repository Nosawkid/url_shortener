from typing import Annotated

import qrcode.constants
from app.limiter import limiter
from redis import Redis
from app.models.clicks import Click
from fastapi.responses import RedirectResponse, StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import date, datetime, time, timedelta, timezone
from app.models.urls import URL
from app.redis_client import get_redis
from app.schemas.urls import URLIn
from fastapi import APIRouter, Depends,HTTPException, Request,Query,BackgroundTasks
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from app.helpers.urls import generate_random_slug
from app.helpers.auth import get_current_user
from app.schemas.common import User
from app.database import get_db,SessionLocal
from ua_parser import parse_user_agent
from redis.exceptions import RedisError
import json
import logging
from config import DOMAIN, REDIRECT_RATE_LIMIT
from io import BytesIO
import qrcode



logger = logging.getLogger(__name__)
CACHE_TTL = 3600


router = APIRouter(prefix="/urls",tags=["URL"])
redirect_router = APIRouter(tags=["Redirect"])

CurrentUser = Annotated[User,Depends(get_current_user)]
DB = Annotated[Session,Depends(get_db)]
Cache = Annotated [Redis,Depends(get_redis)]


def _owned_url(db: Session, user: User, slug: str) -> URL:
    url = db.query(URL).filter(
        URL.slug == slug,
        URL.created_by == user["id"],
    ).first()
    if url is None:
        raise HTTPException(status_code=404, detail="URL not found")
    return url


def _clicks_in_range(db: Session, url_id, start_date: date | None, end_date: date | None):
    query = db.query(Click).filter(Click.url_id == url_id)
    if start_date:
        query = query.filter(Click.created_at >= datetime.combine(start_date, time.min, timezone.utc))
    if end_date:
        # An exclusive upper bound includes the entire end date, including fractional seconds.
        query = query.filter(Click.created_at < datetime.combine(end_date + timedelta(days=1), time.min, timezone.utc))
    return query


def _breakdown(query, column):
    return [
        {"name": name or "Unknown", "clicks": count}
        for name, count in query.with_entities(
            column, func.count(Click.id)
        ).group_by(column).order_by(func.count(Click.id).desc(), column).all()
    ]




@redirect_router.get("/{slug}")
@limiter.limit(REDIRECT_RATE_LIMIT)
def redirect_to_page(slug:str,db:DB, request: Request,cache: Cache,tasks:BackgroundTasks):
    cache_key = f"url:{slug}"
    cached_url = None

    try:
        cached_url = cache.get(cache_key)
    except RedisError:
        logger.warning("Redis Unavailable",exc_info=True)

    if cached_url:
        url_data= json.loads(cached_url)
        url_id = url_data["id"]
        original_link = url_data["original_link"]
    else:
        url = db.query(URL).filter(
            URL.slug == slug,
            URL.is_active == True
        ).first()

        if url is None:
            raise HTTPException(
                status_code= 404,
                detail="Invalid Slug"
            ) 
        url_id = url.id 
        original_link = url.original_link

        try:
            db.close()
            cache.set(
                cache_key,
                json.dumps({
                    "id":url_id,
                    "original_link":original_link
                },default=str),
                ex=CACHE_TTL
            )
        except RedisError:
            logger.warning("Setting redis failed",exc_info=True)
    country_code = (
        request.headers.get("CF-IPCountry")
        or request.headers.get("CloudFront-Viewer-Country")
        or "Unknown"
    )
    user_agent = request.headers.get("user-agent","")
    tasks.add_task(save_analytics,url_id,country_code,user_agent)


    return RedirectResponse(
        url=(original_link),
        status_code=302,
        headers={"Cache-Control":"no-store"}
    )

def save_analytics(url_id,country_code,user_agent):
    parsed = parse_user_agent(user_agent)
    browser = parsed.family if parsed else "Unknown"
    with SessionLocal() as db:
        try:
            click = Click(
                url_id = url_id,
                origin_country = country_code,
                browser = browser
            )
            db.add(click)
            db.commit()
        except SQLAlchemyError:
            db.rollback()
            logger.exception(
                "Click write failed for %s",url_id
            )
    



@router.post("/",)
@limiter.limit("5/minute")
def create_slug(request:Request,data:URLIn,user: User = Depends(get_current_user),db:Session= Depends(get_db)):
    max_retries = 5
    for _ in range(max_retries):
        slug = generate_random_slug(7)
        clean_url = str(data.original_link)
        new_url = URL(original_link = clean_url,slug = slug, created_by = user["id"],is_custom = False,is_active = True)
        db.add(new_url)
        try:
            db.commit()
            db.refresh(new_url)
            return {
                "status":True,
                "short_url": f"{DOMAIN}/{new_url.slug}"
            }
        except IntegrityError:
            db.rollback()

    raise HTTPException(
        status_code=500,
        detail="Could not generate a unique URL, please try again after some time"
    )
    
    



@router.get("/")
@limiter.limit("20/minute")
def get_urls(request:Request,user: CurrentUser,db:DB):
    urls = db.query(URL).filter(URL.created_by == user["id"]).all()
    slugs = [x.slug for x in urls]
    return{
        "status":True,
        "slugs": slugs
    }

@router.get("/qr")
@limiter.limit("3/minute")
def get_qr(request:Request,user:CurrentUser,url:str = Query(...,description="The link to encode into a qr")):
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4
    )
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = BytesIO()
    img.save(buf,format="PNG")
    buf.seek(0)

    return StreamingResponse(buf,media_type="image/png")

    


@router.get("/analytics", tags=["Analytics"])
def get_account_analytics(
    user: CurrentUser,
    db: DB,
    start_date: date | None = None,
    end_date: date | None = None,
):
    """Return click totals and per-link totals for the signed-in user's links."""
    if start_date and end_date and start_date > end_date:
        raise HTTPException(status_code=422, detail="start_date must be on or before end_date")

    urls = db.query(URL).filter(URL.created_by == user["id"]).all()
    url_ids = [url.id for url in urls]
    clicks = db.query(Click).filter(Click.url_id.in_(url_ids)) if url_ids else db.query(Click).filter(False)
    if start_date:
        clicks = clicks.filter(Click.created_at >= datetime.combine(start_date, time.min, timezone.utc))
    if end_date:
        clicks = clicks.filter(Click.created_at < datetime.combine(end_date + timedelta(days=1), time.min, timezone.utc))

    totals = dict(
        db.query(Click.url_id, func.count(Click.id))
        .filter(Click.url_id.in_(url_ids))
        .group_by(Click.url_id).all()
    ) if url_ids else {}
    filtered_totals = dict(
        clicks.with_entities(Click.url_id, func.count(Click.id))
        .group_by(Click.url_id).all()
    ) if url_ids else {}
    return {
        "total_clicks": sum(filtered_totals.values()),
        "total_clicks_all_time": sum(totals.values()),
        "urls": [
            {
                "slug": url.slug,
                "original_link": url.original_link,
                "clicks": filtered_totals.get(url.id, 0),
                "clicks_all_time": totals.get(url.id, 0),
            }
            for url in urls
        ],
        "start_date": start_date,
        "end_date": end_date,
    }


@router.get("/{slug}/analytics", tags=["Analytics"])
def get_url_analytics(
    slug: str,
    user: CurrentUser,
    db: DB,
    start_date: date | None = None,
    end_date: date | None = None,
):
    """Return click totals, daily history, and browser/country breakdowns for a link."""
    if start_date and end_date and start_date > end_date:
        raise HTTPException(status_code=422, detail="start_date must be on or before end_date")

    url = _owned_url(db, user, slug)
    clicks = _clicks_in_range(db, url.id, start_date, end_date)
    total_clicks = clicks.count()
    day_expression = func.date(Click.created_at)
    daily = [
        {"date": str(day), "clicks": count}
        for day, count in clicks.with_entities(
            day_expression, func.count(Click.id)
        ).group_by(day_expression).order_by(day_expression).all()
    ]
    return {
        "slug": url.slug,
        "original_link": url.original_link,
        "total_clicks": total_clicks,
        "countries": _breakdown(clicks, Click.origin_country),
        "browsers": _breakdown(clicks, Click.browser),
        "daily_clicks": daily,
        "start_date": start_date,
        "end_date": end_date,
    }
