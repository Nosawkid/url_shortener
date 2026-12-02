from app.database import Base
from sqlalchemy import String, Integer, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
import uuid



class Click(Base):
    __tablename__ = "clicks"

    url_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("clicks.id"),
        nullable=False
    )

    origin_country: Mapped[str] = mapped_column(
        String(255)
    )

    ip_hash: Mapped[str] = mapped_column(
        String(255)
    )

    browser: Mapped[str] = mapped_column(
        String(255)
    )

    