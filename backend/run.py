"""Local development launcher that limits Uvicorn reload watching to backend/app."""

from __future__ import annotations

from pathlib import Path

import uvicorn

BACKEND_DIR = Path(__file__).resolve().parent


def main() -> None:
    """Start FastAPI dev server watching only backend/app."""
    uvicorn.run(
        "app.main:app",
        app_dir=str(BACKEND_DIR),
        host="127.0.0.1",
        port=8000,
        reload=True,
        reload_dirs=[str(BACKEND_DIR / "app")],
    )


if __name__ == "__main__":
    main()
