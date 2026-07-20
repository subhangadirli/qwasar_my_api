"""Optional read-only GraphQL interface (Strawberry), mounted at /graphql."""
from datetime import datetime

import strawberry
from sqlalchemy import func, select

from app.config import settings
from app.database import SessionLocal
from app.models.earthquake import Earthquake as EarthquakeModel


@strawberry.type
class Earthquake:
    id: int
    external_id: str | None
    place: str
    magnitude: float
    latitude: float
    longitude: float
    depth_km: float | None
    occurred_at: datetime | None


@strawberry.type
class EarthquakePage:
    items: list[Earthquake]
    page: int
    page_size: int
    total: int
    total_pages: int


def _to_gql(row: EarthquakeModel) -> Earthquake:
    return Earthquake(
        id=row.id,
        external_id=row.external_id,
        place=row.place,
        magnitude=row.magnitude,
        latitude=row.latitude,
        longitude=row.longitude,
        depth_km=row.depth_km,
        occurred_at=row.occurred_at,
    )


@strawberry.type
class Query:
    @strawberry.field
    def earthquake(self, id: int) -> Earthquake | None:
        with SessionLocal() as db:
            row = db.get(EarthquakeModel, id)
            return _to_gql(row) if row else None

    @strawberry.field
    def earthquakes(
        self,
        page: int = 1,
        page_size: int = settings.max_page_size,
        min_magnitude: float | None = None,
    ) -> EarthquakePage:
        page = max(page, 1)
        page_size = min(max(page_size, 1), settings.max_page_size)
        with SessionLocal() as db:
            stmt = select(EarthquakeModel)
            count_stmt = select(func.count()).select_from(EarthquakeModel)
            if min_magnitude is not None:
                stmt = stmt.where(EarthquakeModel.magnitude >= min_magnitude)
                count_stmt = count_stmt.where(EarthquakeModel.magnitude >= min_magnitude)
            total = db.scalar(count_stmt) or 0
            rows = db.scalars(
                stmt.order_by(EarthquakeModel.id.desc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            ).all()
            return EarthquakePage(
                items=[_to_gql(r) for r in rows],
                page=page,
                page_size=page_size,
                total=total,
                total_pages=(total + page_size - 1) // page_size,
            )


schema = strawberry.Schema(Query)
