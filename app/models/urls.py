from app.database import Base
import uuid
from sqlalchemy import  String, ForeignKey,Boolean,text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.clicks import Click



class URL(Base):  
    __tablename__ = "urls"

    
    original_link: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    slug: Mapped[str] = mapped_column(
        String,
        nullable=False,
        unique=True
    )

    created_by: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id",ondelete="SET NULL"),
        nullable=True
    )

    is_custom: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default=text("false")
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default=text("false")
    )

    clicks: Mapped[list[Click]] = relationship("Click")


    