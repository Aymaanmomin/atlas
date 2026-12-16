"""Write the OpenAPI schema to apps/api/openapi.json (the source for the web app's generated types).

Usage (from apps/api): uv run python -m scripts.export_openapi
"""

import json
from pathlib import Path

from atlas_api.main import app

OUT = Path(__file__).resolve().parent.parent / "openapi.json"


def render() -> str:
    return json.dumps(app.openapi(), indent=2, sort_keys=True) + "\n"


if __name__ == "__main__":
    OUT.write_text(render())
    print(f"wrote {OUT}")
