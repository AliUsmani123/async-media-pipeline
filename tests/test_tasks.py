from app import dead_letter, tasks
from app.media import MediaError, PermanentMediaError


def test_transient_error_is_retried_then_dead_lettered(monkeypatch, redis_client):
    calls = []

    def always_fails(src, dst):
        calls.append(1)
        raise MediaError("boom")

    monkeypatch.setattr(tasks, "make_thumbnail", always_fails)
    tasks.generate_thumbnail.apply(args=["in.mp4", "out.jpg"])

    # 1 first try + MAX_RETRIES retries
    assert len(calls) == tasks.generate_thumbnail.max_retries + 1
    jobs = dead_letter.list_jobs()
    assert len(jobs) == 1
    assert jobs[0]["payload"]["args"] == ["in.mp4", "out.jpg"]


def test_permanent_error_skips_retries(monkeypatch, redis_client):
    calls = []

    def permanent(src, dst):
        calls.append(1)
        raise PermanentMediaError("input not found")

    monkeypatch.setattr(tasks, "make_thumbnail", permanent)
    tasks.generate_thumbnail.apply(args=["missing.mp4", "out.jpg"])

    assert len(calls) == 1
    assert len(dead_letter.list_jobs()) == 1


def test_recovers_after_transient_failure(monkeypatch, redis_client):
    state = {"n": 0}

    def flaky(src, dst):
        state["n"] += 1
        if state["n"] < 3:
            raise MediaError("temporary")
        return dst

    monkeypatch.setattr(tasks, "make_thumbnail", flaky)
    result = tasks.generate_thumbnail.apply(args=["in.mp4", "out.jpg"])

    assert result.get() == "out.jpg"
    assert dead_letter.list_jobs() == []
