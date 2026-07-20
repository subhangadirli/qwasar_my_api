"""CRUD routes for earthquakes.

- GET endpoints are public (no auth) and cached in Redis.
- POST/PUT/DELETE require a valid Bearer token and invalidate the cache.
"""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.cache import cache
from app.config import settings
from app.core.deps import get_current_user
from app.database import get_db
from app.models.earthquake import Earthquake
from app.models.user import User
from app.schemas.earthquake import (
    EarthquakeCreate,
    EarthquakeOut,
    EarthquakeUpdate,
    PaginatedEarthquakes,
)

router = APIRouter(prefix="/earthquakes", tags=["earthquakes"])

_LIST_CACHE_PREFIX = "eq:list"
_ITEM_CACHE_PREFIX = "eq:item"


def _invalidate_cache() -> None:
    cache.delete_pattern(f"{_LIST_CACHE_PREFIX}:*")
    cache.delete_pattern(f"{_ITEM_CACHE_PREFIX}:*")


@router.get("", response_model=PaginatedEarthquakes)
def list_earthquakes(
    db: Session = Depends(get_db),
    page: int = Query(1, ge=1, description="1-indexed page number"),
    page_size: int = Query(
        settings.max_page_size, ge=1, le=settings.max_page_size, description="Max 20"
    ),
    min_magnitude: float | None = Query(None, ge=-2, le=12),
    q: str | None = Query(None, description="Substring match on place"),
) -> PaginatedEarthquakes:
    """Public, paginated list (max 20 per page). Results are cached in Redis."""
    cache_key = f"{_LIST_CACHE_PREFIX}:{page}:{page_size}:{min_magnitude}:{q}"
    if (cached := cache.get(cache_key)) is not None:
        return PaginatedEarthquakes(**cached)

    stmt = select(Earthquake)
    count_stmt = select(func.count()).select_from(Earthquake)
    if min_magnitude is not None:
        stmt = stmt.where(Earthquake.magnitude >= min_magnitude)
        count_stmt = count_stmt.where(Earthquake.magnitude >= min_magnitude)
    if q:
        stmt = stmt.where(Earthquake.place.ilike(f"%{q}%"))
        count_stmt = count_stmt.where(Earthquake.place.ilike(f"%{q}%"))

    total = db.scalar(count_stmt) or 0
    items = db.scalars(
        stmt.order_by(Earthquake.occurred_at.desc().nullslast(), Earthquake.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    result = PaginatedEarthquakes(
        items=[EarthquakeOut.model_validate(i) for i in items],
        page=page,
        page_size=page_size,
        total=total,
        total_pages=(total + page_size - 1) // page_size,
    )
    cache.set(cache_key, result.model_dump())
    return result


@router.get("/{earthquake_id}", response_model=EarthquakeOut)
def get_earthquake(earthquake_id: int, db: Session = Depends(get_db)) -> Earthquake:
    """Public single-item lookup (cached)."""
    cache_key = f"{_ITEM_CACHE_PREFIX}:{earthquake_id}"
    if (cached := cache.get(cache_key)) is not None:
        return EarthquakeOut(**cached)

    eq = db.get(Earthquake, earthquake_id)
    if not eq:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Earthquake not found")
    cache.set(cache_key, EarthquakeOut.model_validate(eq).model_dump())
    return eq


@router.post("", response_model=EarthquakeOut, status_code=status.HTTP_201_CREATED)
def create_earthquake(
    payload: EarthquakeCreate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> Earthquake:
    eq = Earthquake(**payload.model_dump())
    db.add(eq)
    db.commit()
    db.refresh(eq)
    _invalidate_cache()
    return eq


@router.put("/{earthquake_id}", response_model=EarthquakeOut)
def update_earthquake(
    earthquake_id: int,
    payload: EarthquakeUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> Earthquake:
    eq = db.get(Earthquake, earthquake_id)
    if not eq:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Earthquake not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(eq, field, value)
    db.commit()
    db.refresh(eq)
    _invalidate_cache()
    return eq


@router.delete("/{earthquake_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_earthquake(
    earthquake_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> None:
    eq = db.get(Earthquake, earthquake_id)
    if not eq:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Earthquake not found")
    db.delete(eq)
    db.commit()
    _invalidate_cache()
