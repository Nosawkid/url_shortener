from app.database import Base
from sqlalchemy import  String, Integer,ForeignKey,DateTime,func
from sqlalchemy.orm import Mapped, mapped_column
import uuid
from datetime import datetime, timezone, timedelta


class Subscription(Base):
    __tablename__ = "subscriptions"

    plan_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("plans.id")
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id")
    )

    start_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=func.now(),
        nullable=False
    )

    end_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default= lambda: datetime.now(timezone.utc) + timedelta(days=30),
        nullable=True
    )

    paid_thru: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default= lambda: datetime.now(timezone.utc) + timedelta(days=30),
        nullable=True
    )



