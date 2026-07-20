"""Seed the database with 1k+ real earthquake records from the USGS feed.

Usage:
    python -m scripts.seed                # fetch the last 30 days of quakes
    python -m scripts.seed --admin admin --password secret123

Also creates a default admin user so the protected endpoints are usable.
The USGS "all_month" GeoJSON feed typically contains 8k-12k events.
"""
import argparse
from datetime import datetime, timezone

import httpx
from sqlalchemy import func, select

from app.core.security import hash_password
from app.database import SessionLocal, init_db
from app.models.earthquake import Earthquake
from app.models.user import User

USGS_FEED = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_month.geojson"


def _parse_epoch_ms(value: int | None) -> datetime | None:
    if value is None:
        return None
    return datetime.fromtimestamp(value / 1000, tz=timezone.utc)


def fetch_features() -> list[dict]:
    print(f"Fetching earthquakes from {USGS_FEED} ...")
    with httpx.Client(timeout=60) as client:
        resp = client.get(USGS_FEED)
        resp.raise_for_status()
    features = resp.json().get("features", [])
    print(f"Retrieved {len(features)} features from USGS.")
    return features


def seed_earthquakes() -> int:
    features = fetch_features()
    inserted = 0
    with SessionLocal() as db:
        existing_ids = set(db.scalars(select(Earthquake.external_id)).all())
        for feature in features:
            ext_id = feature.get("id")
            if ext_id in existing_ids:
                continue
            props = feature.get("properties", {})
            geom = feature.get("geometry") or {}
            coords = geom.get("coordinates") or [None, None, None]
            mag = props.get("mag")
            place = props.get("place")
            if mag is None or place is None or coords[0] is None or coords[1] is None:
                continue
            db.add(
                Earthquake(
                    external_id=ext_id,
                    place=place[:255],
                    magnitude=float(mag),
                    longitude=float(coords[0]),
                    latitude=float(coords[1]),
                    depth_km=float(coords[2]) if coords[2] is not None else None,
                    occurred_at=_parse_epoch_ms(props.get("time")),
                )
            )
            existing_ids.add(ext_id)
            inserted += 1
        db.commit()
        total = db.scalar(select(func.count()).select_from(Earthquake))
    print(f"Inserted {inserted} new earthquakes. Total in DB: {total}.")
    return inserted


def ensure_admin(username: str, password: str) -> None:
    with SessionLocal() as db:
        if db.scalar(select(User).where(User.username == username)):
            print(f"Admin user '{username}' already exists.")
            return
        db.add(User(username=username, hashed_password=hash_password(password)))
        db.commit()
        print(f"Created admin user '{username}'.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed earthquake data + admin user.")
    parser.add_argument("--admin", default="admin", help="Admin username to create")
    parser.add_argument("--password", default="admin123", help="Admin password")
    args = parser.parse_args()

    init_db()
    ensure_admin(args.admin, args.password)
    seed_earthquakes()


if __name__ == "__main__":
    main()
