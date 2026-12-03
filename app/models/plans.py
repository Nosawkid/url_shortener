from app.database import Base
from sqlalchemy import  String, Integer
from sqlalchemy.orm import Mapped, mapped_column,relationship
from app.models.subscriptions import Subscription



class Plans(Base):
    __tablename__ = "plans"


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

    subscriptions: Mapped[list["Subscription"]] = relationship("Subscription")


   