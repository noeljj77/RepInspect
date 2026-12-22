"""Fill an account with demo data by calling the API the way the web app does.

Only the outside world is replaced: GitHub serves the sample project and the language model
gives scripted answers. Everything between them is the real code, so the seeded pages show
what the app would really produce.
"""

import io
import zipfile

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.services.ai import jobs as ai_jobs
from app.services.ingestion import pipeline
from app.services.ingestion.github_client import GitHubClient
from app.worker.runner import get_job_runner
from devtools.sample_data import SAMPLE_URL, sample_files, scripted_model
from tests.fakes import FakeGitHub, InlineRunner

EMAIL = "demo@example.com"
NAME = "Demo Student"


def replace_outside_world() -> FakeGitHub:
    """Point this process at the fake GitHub and the scripted model."""
    github = FakeGitHub()
    github.files = sample_files()
    pipeline.create_github_client = lambda: GitHubClient.from_settings(transport=github.transport())
    ai_jobs.create_provider = scripted_model
    return github


def seed(app: FastAPI, github: FakeGitHub, password: str) -> None:
    """Register the demo account and give it repositories in different states."""
    before = app.dependency_overrides.copy()
    app.dependency_overrides[get_job_runner] = InlineRunner  # finish each job before going on
    try:
        # Not used as a context manager: that would run the startup hook, which marks the
        # jobs of a development server running next to this script as interrupted.
        _seed(TestClient(app), github, password)
    finally:
        app.dependency_overrides = before


def _seed(client: TestClient, github: FakeGitHub, password: str) -> None:
    def call(method: str, path: str, **kwargs):
        response = client.request(method, f"/api{path}", **kwargs)
        if response.is_error:
            raise RuntimeError(f"{method} {path} failed: {response.status_code} {response.text}")
        return response.json() if response.content else None

    call(
        "POST",
        "/auth/register",
        json={"email": EMAIL, "display_name": NAME, "password": password},
    )

    # Uploaded as a ZIP and not practised yet.
    web = {p: text for p, text in sample_files().items() if p.startswith("web/")}
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as out:
        for path, text in web.items():
            out.writestr(path, text)
    call("POST", "/repositories/upload?name=lending-desk-web.zip", content=archive.getvalue())

    # Imported once without the tests, then refreshed, so the history has a change to show.
    everything = github.files
    github.files = {p: text for p, text in everything.items() if not p.startswith("tests/")}
    repository = call("POST", "/repositories", json={"url": SAMPLE_URL})
    github.files = everything
    base = f"/repositories/{repository['id']}"
    repository = call("POST", f"{base}/analyses")
    if repository["latest_analysis"]["status"] != "completed":
        raise RuntimeError(f"The import failed: {repository['latest_analysis']['error_message']}")

    call("PATCH", base, json={"labels": ["python", "portfolio"]})
    collection = call("POST", "/collections", json={"name": "Backend interviews"})
    call("PUT", f"/collections/{collection['id']}/repositories/{repository['id']}")
    note = {"body": "Explain why the lock comes before the check.", "path": "desk/reservations.py"}
    call("POST", f"{base}/notes", json={**note, "line": 32})

    for kind in ("overview", "technologies", "report", "file?path=desk/reservations.py"):
        call("POST", f"{base}/ai/{kind}")
    call("POST", f"{base}/chats", json={"question": "How are double bookings prevented?"})

    questions = call("POST", f"{base}/questions", json={"count": 5})["questions"]
    for question, status in zip(questions, ("confident", "practicing"), strict=False):
        call("PATCH", f"{base}/questions/{question['id']}", json={"status": status})

    interview = call("POST", f"{base}/mock-interviews", json={"question_count": 3})
    answer = "The row is locked first, then the code looks for a reservation in that period."
    for _ in range(3):
        call("POST", f"{base}/mock-interviews/{interview['id']}/answer", json={"answer": answer})
