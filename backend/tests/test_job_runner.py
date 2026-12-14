import threading

from app.core.config import get_settings
from app.services.rag import embeddings
from app.worker.runner import JobRunner, get_job_runner


def test_ai_jobs_run_while_an_import_is_using_every_analysis_worker():
    runner = JobRunner(analysis_workers=1, ai_workers=1)
    release, answered = threading.Event(), threading.Event()
    try:
        runner.submit(release.wait, 10, pool="analysis")
        runner.submit(answered.set)

        assert answered.wait(5)
    finally:
        release.set()
        runner.shutdown()


def test_a_crashing_job_does_not_stop_the_next_one():
    runner = JobRunner(analysis_workers=1, ai_workers=1)
    done = threading.Event()

    def crash():
        raise RuntimeError("boom")

    try:
        runner.submit(crash)
        runner.submit(done.set)
        assert done.wait(5)
    finally:
        runner.shutdown()


def test_the_shared_runner_is_replaced_after_a_shutdown():
    first = get_job_runner()
    first.shutdown()
    second = get_job_runner()
    done = threading.Event()

    second.submit(done.set)

    assert second is not first and done.wait(5)
    second.shutdown()


class WordCountModel:
    """Stands in for the real model: the vector says how long the text was."""

    def encode(self, texts, **_):
        return [[float(len(text)), 1.0] for text in texts]


def test_embeddings_come_back_in_the_order_they_were_asked_for():
    embedder = object.__new__(embeddings.SentenceTransformerEmbedder)
    embedder._model = WordCountModel()
    embedder._batch_size = 2
    embedder._lock = threading.Lock()
    embedder.dimension = 2

    vectors = embedder.embed_documents(["aaa", "a", "aaaaa", "aa", "aaaa"])

    assert vectors[:, 0].tolist() == [3, 1, 5, 2, 4]
    assert embedder.embed_documents([]).shape == (0, 2)


def test_the_worker_settings_have_sensible_defaults():
    assert get_settings().ai_workers > get_settings().analysis_workers
