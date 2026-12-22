"""Create (or reset) a demo account in the development database.

    python -m devtools.seed_demo

The login is written to backend/data/demo-login.txt, which git ignores. Running it again
starts the demo account over; other accounts are never touched.
"""

import os
import secrets

# Set before the app is imported, because that is when settings are read. The key only has to
# be present: the scripted model answers, and nothing is sent to Gemini or GitHub.
os.environ["LLM_PROVIDER"] = "gemini"
os.environ["GEMINI_API_KEY"] = "not-used"
os.environ["GITHUB_TOKEN"] = ""
os.environ["LOG_LEVEL"] = "WARNING"

from sqlalchemy import make_url  # noqa: E402

from app.core.config import BACKEND_DIR, Settings, get_settings  # noqa: E402
from app.db.session import SessionLocal  # noqa: E402
from app.main import create_app  # noqa: E402
from app.services import library, repositories, users  # noqa: E402
from devtools import seeding  # noqa: E402

LOGIN_FILE = BACKEND_DIR / "data" / "demo-login.txt"


def refuse_outside_development(settings: Settings) -> None:
    if settings.app_env == "production":
        raise SystemExit("Refusing to create demo data: APP_ENV is production.")
    host = make_url(settings.database_url).host
    if host not in ("localhost", "127.0.0.1"):
        raise SystemExit(f"Refusing to create demo data: the database is on {host}, not here.")


def saved_password() -> str | None:
    if not LOGIN_FILE.is_file():
        return None
    return LOGIN_FILE.read_text(encoding="utf-8").splitlines()[1].removeprefix("password: ")


def remove_previous(password: str | None) -> None:
    with SessionLocal() as db:
        user = users.get_by_email(db, seeding.EMAIL)
        if user is None:
            return
        # Only delete an account this script made: the one its saved password opens.
        if password is None or not users.authenticate(db, email=user.email, password=password):
            raise SystemExit(
                f"{seeding.EMAIL} exists but was not created by this script. Nothing was changed."
            )
        for repository in repositories.list_for_user(db, user.id):
            library.delete_repository(db, repository)  # removes its files on disk too
        db.delete(user)
        db.commit()


def main() -> None:
    refuse_outside_development(get_settings())
    password = saved_password()
    remove_previous(password)
    password = password or secrets.token_urlsafe(12)
    LOGIN_FILE.parent.mkdir(parents=True, exist_ok=True)
    # Written first, so an account left by a failed run can still be reset by the next one.
    LOGIN_FILE.write_text(f"email: {seeding.EMAIL}\npassword: {password}\n", encoding="utf-8")

    github = seeding.replace_outside_world()
    seeding.seed(create_app(), github, password)
    print(f"Demo account ready. The login is in {LOGIN_FILE}")


if __name__ == "__main__":
    main()
