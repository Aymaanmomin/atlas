"""FastAPI application factory. Every public route lives under /api/v1."""

from fastapi import APIRouter, FastAPI

from atlas_api import __version__
from atlas_api.routes import companies, health, search

API_PREFIX = "/api/v1"


def create_app() -> FastAPI:
    app = FastAPI(
        title="Atlas API",
        version=__version__,
        description="Read-only financial intelligence API covering the S&P 500.",
        openapi_url=f"{API_PREFIX}/openapi.json",
        docs_url=f"{API_PREFIX}/docs",
        redoc_url=None,
    )
    v1 = APIRouter(prefix=API_PREFIX)
    v1.include_router(health.router)
    v1.include_router(search.router)
    v1.include_router(companies.router)
    app.include_router(v1)
    return app


app = create_app()
