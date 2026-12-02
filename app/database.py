from sqlalchemy import create_engine, Uuid,text, func, DateTime
from sqlalchemy.orm import DeclarativeBase, sessionmaker, Mapped, mapped_column
from config import DB_URL
import uuid
from datetime import datetime, timezone


engine = create_engine(DB_URL)

SessionLocal = sessionmaker(autoflush=False,bind=engine)

class Base(DeclarativeBase):

    __abstract__ = True


    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()")
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone = True),
        server_default = func.now()
    )
    


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()