import pytest

from app import config, enqueue


def test_rejects_when_queue_is_full(redis_client, monkeypatch):
    monkeypatch.setattr(config, "MAX_QUEUE_DEPTH", 3)
    for i in range(3):
        redis_client.rpush(config.QUEUE_NAME, f"job-{i}")

    with pytest.raises(enqueue.QueueFull):
        enqueue.submit("in.mp4", "out.jpg", r=redis_client)


def test_accepts_when_below_limit(redis_client, monkeypatch):
    monkeypatch.setattr(config, "MAX_QUEUE_DEPTH", 3)

    class Fake:
        id = "abc"

    monkeypatch.setattr(enqueue.generate_thumbnail, "delay", lambda *a, **k: Fake())
    assert enqueue.submit("in.mp4", "out.jpg", r=redis_client) == "abc"
