"""Vercel entrypoint: Vercel's FastAPI detection imports `app` from this file."""

from atlas_api.main import app

__all__ = ["app"]
