from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base

class Affectation(Base):
    __tablename__ = "affectations"
    __table_args__ = (CheckConstraint("idclient <> idmanager", name="ck_affectation_distinct"),)
    
    id: Mapped[int] = mapped_column(primary_key=True)
    idclient: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    idmanager: Mapped[int] = mapped_column(ForeignKey("user.id"), index=True)
    date_affectation: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    