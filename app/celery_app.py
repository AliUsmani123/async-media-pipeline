from celery import Celery

from . import config

app = Celery(
    "media_pipeline",
    broker=config.REDIS_URL,
    backend=config.REDIS_URL,
    include=["app.tasks"],
)

app.conf.update(
    task_default_queue=config.QUEUE_NAME,
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    # Ack only after the task finishes, so a crashed worker's job is redelivered.
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    # One job at a time per worker process: a slow job cannot hoard a backlog.
    worker_prefetch_multiplier=1,
    result_expires=3600,
)
