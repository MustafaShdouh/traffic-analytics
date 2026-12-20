"""Write the API schema to frontend/openapi.json (used by `npm run generate-client`).

    uv run python -m app.scripts.export_openapi
"""

import json

from app.core.config import REPO_ROOT
from app.main import app


def main() -> None:
    target = REPO_ROOT / "frontend" / "openapi.json"
    target.write_text(json.dumps(app.openapi(), indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {target}")


if __name__ == "__main__":
    main()
