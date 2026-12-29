"""Check the imports, bundled rule references, and Flask routes used on Vercel."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from main import app
from ml_handoff.services.growth_service import refs


def main() -> None:
    # Load the CSV and JSON files that classification needs at runtime.
    refs()

    client = app.test_client()
    for path in ("/", "/health"):
        response = client.get(path)
        if response.status_code != 200:
            raise SystemExit(f"{path} returned HTTP {response.status_code}")

    health = client.get("/health").get_json()
    if not isinstance(health, dict) or health.get("status") != "online":
        raise SystemExit(f"/health returned unexpected response: {health!r}")

    print("Vercel runtime smoke check passed: imports, references, /, /health")


if __name__ == "__main__":
    main()
