"""Run long jobs (repository analysis) outside the HTTP request.

Jobs run in a small thread pool inside the API process. Their state is stored in the
database, so a restart loses nothing except jobs that were mid-run (those are marked
failed on startup, see services/repositories.mark_interrupted). If load grows, this
can be swapped for a real queue (Redis + a worker process) behind the same `submit`.

There are two pools. Imports and indexing use the CPU for up to minutes; AI jobs mostly wait
for a reply from the model. Sharing one pool would leave a chat question stuck behind
someone else's import.
"""

import logging
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from typing import Any, Literal

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class JobRunner:
    def __init__(self, analysis_workers: int, ai_workers: int):
        # ThreadPoolExecutor starts its threads on demand, so an idle pool costs nothing.
        self._pools = {
            "analysis": ThreadPoolExecutor(analysis_workers, thread_name_prefix="analysis"),
            "ai": ThreadPoolExecutor(ai_workers, thread_name_prefix="ai"),
        }

    def submit(
        self, job: Callable[..., None], *args: Any, pool: Literal["analysis", "ai"] = "ai"
    ) -> None:
        self._pools[pool].submit(self._run, job, *args)

    @staticmethod
    def _run(job: Callable[..., None], *args: Any) -> None:
        try:
            job(*args)
        except Exception:
            # Jobs record their own failures; this is the last line of defence so a
            # bug can never kill the worker thread silently.
            logger.exception("Background job crashed")

    def shutdown(self) -> None:
        for pool in self._pools.values():
            pool.shutdown(wait=False, cancel_futures=True)
        get_job_runner.cache_clear()  # a pool cannot be reused once it is shut down


@lru_cache
def get_job_runner() -> JobRunner:
    """FastAPI dependency. Tests override it with a runner that executes inline."""
    settings = get_settings()
    return JobRunner(settings.analysis_workers, settings.ai_workers)
