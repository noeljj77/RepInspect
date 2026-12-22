"""The backend used by the end-to-end tests: the real app with demo data and no internet.

    python -m devtools.e2e_server        (Playwright starts it, see frontend/playwright.config.ts)

It has its own database, emptied on every start, and its own folder for stored files.
"""

import os
import tempfile

DATABASE_URL = os.environ.get(
    "E2E_DATABASE_URL",
    "postgresql+psycopg://repinspect:repinspect@localhost:5433/repinspect_e2e",
)
PORT = int(os.environ.get("E2E_API_PORT", "8010"))
PASSWORD = "only-for-end-to-end-tests"  # the same as in frontend/e2e/demo.ts

_files = tempfile.TemporaryDirectory(prefix="repinspect-e2e-", ignore_cleanup_errors=True)
os.environ.update(
    APP_ENV="test",
    DATABASE_URL=DATABASE_URL,
    ARTIFACT_DIR=_files.name,
    JWT_SECRET="only-for-end-to-end-tests-0123456789",
    LLM_PROVIDER="gemini",
    GEMINI_API_KEY="not-used",
    GITHUB_TOKEN="",
    MAX_AI_REQUESTS_PER_USER_PER_DAY="1000",
)

import uvicorn  # noqa: E402
from alembic.config import Config  # noqa: E402
from sqlalchemy import make_url, text  # noqa: E402

from alembic import command  # noqa: E402
from app.core.config import BACKEND_DIR  # noqa: E402
from app.db.session import engine  # noqa: E402
from app.main import create_app  # noqa: E402
from app.services.rag import embeddings  # noqa: E402
from devtools import seeding  # noqa: E402
from devtools.database import ensure_database  # noqa: E402
from tests.fakes import FakeEmbedder  # noqa: E402


def main() -> None:
    if not (make_url(DATABASE_URL).database or "").endswith("_e2e"):
        raise SystemExit("The end-to-end database is emptied, so its name must end in _e2e.")
    ensure_database(DATABASE_URL)
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    command.upgrade(config, "head")
    with engine.begin() as connection:
        connection.execute(text("TRUNCATE TABLE users CASCADE"))

    embeddings.get_embedder = FakeEmbedder  # no PyTorch, no model download
    app = create_app()
    seeding.seed(app, seeding.replace_outside_world(), PASSWORD)
    uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="warning")


if __name__ == "__main__":
    main()
