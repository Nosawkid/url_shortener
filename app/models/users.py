from app.database import Base
import uuid
from sqlalchemy import Uuid, String, Integer, DateTime,func
from datetime import datetime, timezone
from sqlalchemy.orm import Mapped, mapped_column





class Users(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4
    )

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    email: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        unique=True
    )

    hashed_password: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    urls_created: Mapped[int] = mapped_column(
        Integer,
        default = 0
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone = True),
        server_default = func.now()
    )
