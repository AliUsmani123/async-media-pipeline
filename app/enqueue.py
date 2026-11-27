from . import config, dead_letter
from .tasks import generate_thumbnail


class QueueFull(Exception):
    """Backpressure signal: the caller should slow down or try later."""


def queue_depth(r=None) -> int:
    r = r or dead_letter.client()
    return r.llen(config.QUEUE_NAME)


def submit(src: str, dst: str, r=None) -> str:
    r = r or dead_letter.client()
    depth = queue_depth(r)
    if depth >= config.MAX_QUEUE_DEPTH:
        raise QueueFull(f"queue depth {depth} >= limit {config.MAX_QUEUE_DEPTH}")
    return generate_thumbnail.delay(src, dst).id
