from app.database import Base
import uuid
from datetime import datetime, timezone
from sqlalchemy import Uuid, String, Integer, DateTime,func
from sqlalchemy.orm import Mapped, mapped_column



class Plans(Base):
    __tablename__ = "plans"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4
    )

    plan_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    price: Mapped[int] = mapped_column(
        Integer,
        default = 0
    )

    allowed_urls: Mapped[int] = mapped_column(
        Integer,
        default = 25
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )