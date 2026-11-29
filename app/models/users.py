from app.database import Base
import uuid
from sqlalchemy import Uuid, String 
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

