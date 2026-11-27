from celery import Task

from . import config, dead_letter
from .celery_app import app
from .media import MediaError, PermanentMediaError, make_thumbnail


class PipelineTask(Task):
    """Runs once a job has failed for good (retries used up, or non-retryable)."""

    def on_failure(self, exc, task_id, args, kwargs, einfo):
        dead_letter.push(
            job_id=task_id,
            payload={"args": list(args), "kwargs": kwargs},
            error=repr(exc),
            attempts=self.request.retries + 1,
        )


@app.task(bind=True, base=PipelineTask, max_retries=config.MAX_RETRIES)
def generate_thumbnail(self, src: str, dst: str) -> str:
    try:
        return make_thumbnail(src, dst)
    except PermanentMediaError:
        raise  # no point retrying: fail now, land in the dead-letter queue
    except MediaError as exc:
        # Exponential backoff: 1s, 2s, 4s ... capped.
        delay = min(2 ** self.request.retries, config.RETRY_BACKOFF_CAP_SECONDS)
        raise self.retry(exc=exc, countdown=delay)
