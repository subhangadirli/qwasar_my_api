from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Earthquake(Base):
    __tablename__ = "earthquakes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # external_id is the USGS event id; used to avoid duplicate seeding.
    external_id: Mapped[str | None] = mapped_column(String(64), unique=True, index=True, nullable=True)
    place: Mapped[str] = mapped_column(String(255), nullable=False)
    magnitude: Mapped[float] = mapped_column(Float, index=True, nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    depth_km: Mapped[float | None] = mapped_column(Float, nullable=True)
    occurred_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
