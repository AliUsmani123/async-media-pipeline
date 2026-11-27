import os

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
QUEUE_NAME = os.getenv("QUEUE_NAME", "media")
DEAD_LETTER_KEY = os.getenv("DEAD_LETTER_KEY", "dead_letter")

# Backpressure: refuse new jobs when the queue is this deep.
MAX_QUEUE_DEPTH = int(os.getenv("MAX_QUEUE_DEPTH", "100"))

# Retries for transient failures (timeouts, ffmpeg hiccups).
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "3"))
RETRY_BACKOFF_CAP_SECONDS = int(os.getenv("RETRY_BACKOFF_CAP_SECONDS", "60"))
