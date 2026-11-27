"""Dead-letter store: jobs that failed for good, kept in a Redis list for inspection and replay."""
import json
import time

import redis

from . import config


def client() -> redis.Redis:
    return redis.Redis.from_url(config.REDIS_URL, decode_responses=True)


def push(job_id, payload, error, attempts, r=None) -> None:
    r = r or client()
    r.rpush(
        config.DEAD_LETTER_KEY,
        json.dumps(
            {
                "job_id": job_id,
                "payload": payload,
                "error": error,
                "attempts": attempts,
                "failed_at": time.time(),
            }
        ),
    )


def list_jobs(limit=50, r=None):
    r = r or client()
    return [json.loads(x) for x in r.lrange(config.DEAD_LETTER_KEY, 0, limit - 1)]


def pop_all(r=None):
    r = r or client()
    items = []
    while (raw := r.lpop(config.DEAD_LETTER_KEY)) is not None:
        items.append(json.loads(raw))
    return items
