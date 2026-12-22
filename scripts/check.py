"""Run every check that CI runs (except building the Docker images), then print a summary.

    python scripts/check.py            everything, about two minutes
    python scripts/check.py --quick    without the end-to-end tests
"""

import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND, FRONTEND = ROOT / "backend", ROOT / "frontend"
VENV = BACKEND / ".venv" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
PYTHON = str(VENV if VENV.exists() else sys.executable)

# Each group runs at the same time as the others in its stage; its steps run in order.
CHECKS = [
    ("backend style", BACKEND, [f'"{PYTHON}" -m ruff check .', f'"{PYTHON}" -m ruff format --check .']),
    ("backend tests", BACKEND, [f'"{PYTHON}" -m pytest -q -n 4']),
    ("frontend", FRONTEND, ["npm run lint", "npx tsc -b", "npm test"]),
]
# On its own afterwards: a busy machine makes browser tests slow. It also builds the app.
END_TO_END = [("end-to-end", FRONTEND, ["npm run test:e2e"])]


def run(group: tuple[str, Path, list[str]]) -> bool:
    name, folder, commands = group
    start = time.monotonic()
    for command in commands:
        done = subprocess.run(
            command, cwd=folder, shell=True, text=True, encoding="utf-8", errors="replace",
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        )  # fmt: skip
        if done.returncode != 0:
            print(f"\nFAILED {name}: {command}\n{done.stdout[-6000:]}", flush=True)
            return False
    print(f"ok     {name} ({time.monotonic() - start:.0f} s)", flush=True)
    return True


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    # The container stops when Docker does, and the tests would hang without it.
    if subprocess.run("docker compose up -d --wait", cwd=ROOT, shell=True).returncode != 0:
        print("The database did not start. Is Docker running?")
        return 1
    with ThreadPoolExecutor() as pool:
        passed = list(pool.map(run, CHECKS))
    if "--quick" not in sys.argv[1:]:
        passed += map(run, END_TO_END)
    return 0 if all(passed) else 1


if __name__ == "__main__":
    sys.exit(main())
