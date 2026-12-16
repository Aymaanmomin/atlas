"""Liveness endpoint used by the web app and uptime checks."""

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from atlas_api import __version__
from atlas_api.config import get_settings

router = APIRouter(tags=["meta"])


class HealthResponse(BaseModel):
    status: Literal["ok"]
    version: str
    env: str


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok", version=__version__, env=get_settings().env)
