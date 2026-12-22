import pytest

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.models import User
from app.services.ai import jobs as ai_jobs
from app.services.ingestion import pipeline
from devtools import sample_data, seeding

PASSWORD = "only-for-this-test"


@pytest.fixture
def seeded(app, client, llm, monkeypatch):
    # Registered with monkeypatch first, so the originals come back after the test.
    monkeypatch.setattr(pipeline, "create_github_client", pipeline.create_github_client)
    monkeypatch.setattr(ai_jobs, "create_provider", ai_jobs.create_provider)
    seeding.seed(app, seeding.replace_outside_world(), PASSWORD)
    login = client.post("/api/auth/login", json={"email": seeding.EMAIL, "password": PASSWORD})
    assert login.status_code == 200
    return next(r for r in client.get("/api/repositories").json() if r["source_type"] == "github")


def _citations(value):
    if isinstance(value, dict):
        return value.get("citations", []) + [c for v in value.values() for c in _citations(v)]
    if isinstance(value, list):
        return [c for v in value for c in _citations(v)]
    return []


def test_the_demo_account_has_something_on_every_page(client, seeded):
    base = f"/api/repositories/{seeded['id']}"
    get = lambda path: client.get(f"{base}{path}").json()  # noqa: E731

    assert seeded["practice"] == {"total": 5, "practicing": 1, "confident": 1}
    assert seeded["labels"] == ["python", "portfolio"] and len(seeded["collection_ids"]) == 1
    assert [v["status"] for v in get("/analyses")] == ["completed", "completed"]
    assert len(get("/notes")) == 1
    assert get("/index")["status"] == "ready"
    [chat] = get("/chats")
    reply = get(f"/chats/{chat['id']}")["messages"][1]
    assert reply["status"] == "completed" and len(reply["details"]["citations"]) == 3
    [interview] = get("/mock-interviews")
    assert interview["status"] == "completed" and interview["percent"] == 75


def test_every_scripted_quote_is_really_in_the_sample_project(client, seeded):
    base = f"/api/repositories/{seeded['id']}"

    for kind in ("overview", "report", "file?path=desk/reservations.py"):
        content = client.get(f"{base}/ai/{kind}").json()["content"]
        assert _citations(content), kind
        assert content["removed_citations"] == 0, kind
    for question in client.get(f"{base}/questions").json()["questions"]:
        assert question["grounded"] and question["removed_citations"] == 0


def test_a_citation_of_missing_text_is_an_error():
    with pytest.raises(StopIteration):
        sample_data.cite("desk/main.py", "this is not in the file")


def _seed_demo(monkeypatch, tmp_path):
    for name in ("LLM_PROVIDER", "GEMINI_API_KEY", "GITHUB_TOKEN", "LOG_LEVEL"):
        monkeypatch.setenv(name, "")  # the script sets these on import; undo that afterwards
    from devtools import seed_demo

    monkeypatch.setattr(seed_demo, "LOGIN_FILE", tmp_path / "demo-login.txt")
    return seed_demo


@pytest.mark.parametrize(
    ("setting", "value"),
    [("app_env", "production"), ("database_url", "postgresql+psycopg://u:p@db.example.com/app")],
)
def test_demo_data_is_refused_outside_development(monkeypatch, tmp_path, setting, value):
    seed_demo = _seed_demo(monkeypatch, tmp_path)
    monkeypatch.setattr(get_settings(), setting, value)

    with pytest.raises(SystemExit, match="Refusing"):
        seed_demo.main()


def test_an_account_the_script_did_not_make_is_left_alone(client, monkeypatch, tmp_path):
    seed_demo = _seed_demo(monkeypatch, tmp_path)
    client.post(
        "/api/auth/register",
        json={"email": seeding.EMAIL, "display_name": "Someone", "password": "their-own-password"},
    )

    with pytest.raises(SystemExit, match="Nothing was changed"):
        seed_demo.main()

    with SessionLocal() as db:
        assert db.query(User).count() == 1


def test_running_it_again_starts_the_demo_account_over(client, llm, monkeypatch, tmp_path):
    seed_demo = _seed_demo(monkeypatch, tmp_path)
    monkeypatch.setattr(pipeline, "create_github_client", pipeline.create_github_client)
    monkeypatch.setattr(ai_jobs, "create_provider", ai_jobs.create_provider)

    seed_demo.main()
    password = seed_demo.saved_password()
    seed_demo.main()

    assert seed_demo.saved_password() == password
    login = {"email": seeding.EMAIL, "password": password}
    assert client.post("/api/auth/login", json=login).status_code == 200
    assert len(client.get("/api/repositories").json()) == 2
