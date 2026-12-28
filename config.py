from dotenv import load_dotenv
import os

load_dotenv()

POSTGRES_USER = os.getenv("POSTGRES_USER")
POSTGRES_DB = os.getenv("POSTGRES_DB")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD")
POSTGRES_PORT = os.getenv("POSTGRES_PORT")

DB_URL = os.getenv("DATABASE_URL") or (
    f"postgresql://{POSTGRES_USER}:{POSTGRES_PASSWORD}@localhost:{POSTGRES_PORT}/{POSTGRES_DB}"
)


PEPPER_SECRET = os.getenv("PEPPER_SECRET")
JWT_SECRET=os.getenv("JWT_SECRET")
SECRET_KEY_EXPIRY_MINUTES=os.getenv("SECRET_KEY_EXPIRY_MINUTES")
JWT_ALGORITHM=os.getenv("JWT_ALGORITHM")

REDIS_URL = os.getenv("REDIS_URL")
DOMAIN = os.getenv("DOMAIN")
REDIRECT_RATE_LIMIT = os.getenv("REDIRECT_RATE_LIMIT", "120/minute")
