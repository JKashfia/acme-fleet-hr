"""Write the API document to docs/api/openapi.json: python -m app.export_openapi"""

import json
import sys
from pathlib import Path

from app.main import create_app

OUTPUT = Path(__file__).resolve().parent.parent / "docs" / "api" / "openapi.json"


def render() -> str:
    """The document as stable, readable JSON (Bangla kept as text)."""
    return json.dumps(create_app().openapi(), indent=2, ensure_ascii=False) + "\n"


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render(), encoding="utf-8", newline="\n")
    sys.stdout.write(f"Wrote {OUTPUT}\n")


if __name__ == "__main__":
    main()
