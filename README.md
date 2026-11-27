# async-media-pipeline

A small, tested example of how I build asynchronous job pipelines: a Celery + Redis worker that turns videos into thumbnails with FFmpeg, with the failure handling that real queues need.

This is a demo built from scratch with synthetic data. It is not taken from any client or employer code.

## What it shows

| Concern | How it is handled | Where |
|---|---|---|
| Transient failures | Retries with exponential backoff (1s, 2s, 4s, capped) | `app/tasks.py` |
| Permanent failures | Detected and sent straight to the dead-letter queue, no wasted retries | `app/media.py`, `app/tasks.py` |
| Dead-letter handling | Failed jobs stored in a Redis list with error and attempt count; `replay` re-submits them | `app/dead_letter.py`, `app/cli.py` |
| Backpressure | `submit()` refuses new jobs once queue depth passes a limit, so callers can slow down | `app/enqueue.py` |
| Worker crashes | `acks_late` + `reject_on_worker_lost`: a job is only acknowledged after it finishes, so a dead worker's job is redelivered | `app/celery_app.py` |
| Fair scheduling | `prefetch_multiplier=1`: a worker takes one job at a time, so one slow job cannot hoard a backlog | `app/celery_app.py` |

## Flow

```
client --submit()--> [depth check] --> Redis queue "media" --> worker(s) --> FFmpeg --> output
                         |                                         |
                    QueueFull (reject)                    transient error: retry with backoff
                                                          permanent / retries exhausted:
                                                                   v
                                                         Redis list "dead_letter" --> inspect / replay
```

## Run it

Needs Docker, or Python 3.10+ with Redis and FFmpeg installed.

```bash
# with Docker
docker compose up -d --build
ffmpeg -f lavfi -i testsrc=duration=3:size=640x360:rate=10 samples/demo.mp4
docker compose run --rm worker python -m app.cli submit samples/demo.mp4 output/demo.jpg
```

```bash
# without Docker
pip install -r requirements.txt
celery -A app.celery_app worker -Q media -c 2 --loglevel=INFO   # terminal 1
python -m app.cli submit samples/demo.mp4 output/demo.jpg        # terminal 2
python -m app.cli dlq        # list failed jobs
python -m app.cli replay     # re-submit them
python -m app.cli depth      # current queue depth
```

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

The tests cover: a transient error is retried then dead-lettered, a permanent error skips retries, a flaky job recovers, backpressure rejects when full, and a real FFmpeg thumbnail is produced from a generated video.

## Design notes and tradeoffs

- **Celery + Redis** keeps the demo small and runnable anywhere. At higher volume I would consider SQS or RabbitMQ for stronger delivery guarantees and visibility-timeout control, or Kafka when ordering and replay matter.
- **Dead-letter in a Redis list** is simple and inspectable. In production I would want durable storage (a database or SQS DLQ) so that a Redis restart does not lose failed jobs.
- **Queue depth as backpressure** is a coarse signal. A better one weighs job cost (a 4K video costs more than a 480p one) or uses worker utilization.
- **Retries are not idempotency.** The thumbnail step is safe to repeat because it overwrites the same output file. Non-idempotent steps would need a job key or deduplication.
- **Not included:** metrics and alerting, autoscaling workers, GPU scheduling, and authentication. These are the next steps for a real system.
