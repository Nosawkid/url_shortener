from app.database import Base
from sqlalchemy import  String, Integer,text
from sqlalchemy.orm import Mapped, mapped_column,relationship
from app.models.urls import URL
from app.models.subscriptions import Subscription




class Users(Base):
    __tablename__ = "users"

   
    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    email: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        unique=True,
        
    )

    hashed_password: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    urls_created: Mapped[int] = mapped_column(
        Integer,
        default = 0,
    )


    urls: Mapped[list[URL]] = relationship("URL")

    subscriptions: Mapped[list[Subscription]] = relationship("Subscription")
