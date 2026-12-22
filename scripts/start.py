"""Run RepInspect on this computer: python scripts/start.py

The first run installs everything and takes a few minutes. Later runs only start the
database, the backend and the frontend, then open the app. Ctrl+C stops the backend and
the frontend. Needs Python 3.11+, Node.js 20+ and Docker.
"""

import secrets
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
import venv
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND, FRONTEND = ROOT / "backend", ROOT / "frontend"
VENV = BACKEND / ".venv"
PYTHON = VENV / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
DEV_SECRET = "dev-only-secret-do-not-use-in-production-0000"
APP_URL = "http://localhost:5173"
HEALTH_URL = "http://127.0.0.1:8000/api/health"


def run(*command: str | Path, cwd: Path) -> None:
    # which() finds npm.cmd on Windows, where plain "npm" cannot be started directly.
    program = shutil.which(str(command[0])) or str(command[0])
    if subprocess.run([program, *map(str, command[1:])], cwd=cwd).returncode != 0:
        sys.exit(f"\nThis step failed: {' '.join(map(str, command))}")


def check_requirements() -> None:
    if sys.version_info < (3, 11):  # noqa: UP036
        sys.exit("RepInspect needs Python 3.11 or newer.")
    for program, name in (("node", "Node.js 20+"), ("npm", "Node.js 20+"), ("docker", "Docker")):
        if not shutil.which(program):
            sys.exit(f"{name} is not installed (or not on PATH).")
    if subprocess.run(["docker", "info"], capture_output=True).returncode != 0:
        sys.exit("Docker is not running. Start Docker Desktop and try again.")
    for port in (8000, 5173):
        with socket.socket() as probe:
            if probe.connect_ex(("127.0.0.1", port)) == 0:
                sys.exit(f"Port {port} is in use. Is RepInspect already running?")


def install() -> None:
    """Set up whatever is missing or out of date."""
    env_file = BACKEND / ".env"
    if not env_file.exists():
        example = (BACKEND / ".env.example").read_text(encoding="utf-8")
        settings = example.replace(DEV_SECRET, secrets.token_urlsafe(48))
        env_file.write_text(settings, encoding="utf-8")
        print("Created backend/.env. Add a GEMINI_API_KEY there to turn on the AI features.")

    if not PYTHON.exists():
        venv.create(VENV, with_pip=True)
    # A copy of pyproject.toml from the last install shows whether it has changed since.
    wanted = (BACKEND / "pyproject.toml").read_bytes()
    installed = VENV / "installed-pyproject.toml"
    if not installed.exists() or installed.read_bytes() != wanted:
        print("Installing the backend (a few minutes the first time)...")
        run(PYTHON, "-m", "pip", "install", "--quiet", "-e", ".", cwd=BACKEND)
        installed.write_bytes(wanted)

    # npm writes this file at the end of each install.
    lock, done = FRONTEND / "package-lock.json", FRONTEND / "node_modules/.package-lock.json"
    if not done.exists() or done.stat().st_mtime < lock.stat().st_mtime:
        print("Installing the frontend...")
        run("npm", "ci", cwd=FRONTEND)


def serve() -> None:
    """Run the backend and frontend until Ctrl+C, or until one of them stops."""
    # Both listen on this computer only. Vite is started without npm so that stopping it
    # does not leave a child process behind.
    servers = [
        subprocess.Popen([PYTHON, "-m", "uvicorn", "app.main:app", "--port", "8000"], cwd=BACKEND),
        subprocess.Popen(
            [shutil.which("node"), "node_modules/vite/bin/vite.js", "--strictPort"], cwd=FRONTEND
        ),
    ]
    opened = False
    try:
        while all(server.poll() is None for server in servers):
            if not opened and is_up(HEALTH_URL) and is_up(APP_URL):
                print(f"\nRepInspect is running at {APP_URL}. Press Ctrl+C to stop.\n", flush=True)
                webbrowser.open(APP_URL)
                opened = True
            time.sleep(0.5)
        sys.exit("\nA server stopped by itself. The messages above say why.")
    except KeyboardInterrupt:
        print("\nStopping...")
    finally:
        for server in servers:
            server.terminate()
        for server in servers:
            server.wait()


def is_up(url: str) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=2):
            return True
    except OSError:
        return False


def main() -> None:
    check_requirements()
    install()
    run("docker", "compose", "up", "-d", "--wait", cwd=ROOT)
    run(PYTHON, "-m", "alembic", "upgrade", "head", cwd=BACKEND)
    serve()


if __name__ == "__main__":
    main()
