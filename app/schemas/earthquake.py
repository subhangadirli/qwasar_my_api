from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class EarthquakeBase(BaseModel):
    place: str = Field(min_length=1, max_length=255)
    magnitude: float = Field(ge=-2, le=12)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    depth_km: float | None = None
    occurred_at: datetime | None = None


class EarthquakeCreate(EarthquakeBase):
    external_id: str | None = None


class EarthquakeUpdate(BaseModel):
    """All fields optional -> supports partial updates (PATCH-style via PUT)."""

    place: str | None = Field(default=None, min_length=1, max_length=255)
    magnitude: float | None = Field(default=None, ge=-2, le=12)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    depth_km: float | None = None
    occurred_at: datetime | None = None


class EarthquakeOut(EarthquakeBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    external_id: str | None = None
    created_at: datetime


class PaginatedEarthquakes(BaseModel):
    items: list[EarthquakeOut]
    page: int
    page_size: int
    total: int
    total_pages: int
