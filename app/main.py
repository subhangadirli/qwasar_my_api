"""Application entrypoint: wires routers, GraphQL, docs and startup."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from strawberry.fastapi import GraphQLRouter

from app.cache import cache
from app.config import settings
from app.database import init_db
from app.graphql.schema import schema
from app.routers import auth, earthquakes


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description=(
        "A backend API serving 1k+ earthquake records (seeded from USGS).\n\n"
        "- **Public** GET endpoints with pagination (max 20/page) and Redis caching.\n"
        "- **Protected** POST/PUT/DELETE via OAuth2 Bearer (JWT) tokens.\n"
        "- Optional GraphQL interface at `/graphql`."
    ),
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.include_router(auth.router, prefix=settings.api_v1_prefix)
app.include_router(earthquakes.router, prefix=settings.api_v1_prefix)
app.include_router(GraphQLRouter(schema), prefix="/graphql")


@app.get("/", tags=["meta"])
def root() -> dict:
    return {
        "name": settings.app_name,
        "docs": "/docs",
        "graphql": "/graphql",
        "api": settings.api_v1_prefix,
    }


@app.get("/health", tags=["meta"])
def health() -> dict:
    return {"status": "ok", "cache": "enabled" if cache.enabled else "disabled"}
