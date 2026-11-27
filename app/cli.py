import argparse
import json

from . import dead_letter
from .enqueue import QueueFull, queue_depth, submit


def main() -> None:
    p = argparse.ArgumentParser(prog="python -m app.cli")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("submit", help="enqueue a thumbnail job")
    s.add_argument("src")
    s.add_argument("dst")

    sub.add_parser("depth", help="show queue depth")
    sub.add_parser("dlq", help="list dead-letter jobs")
    sub.add_parser("replay", help="re-submit every dead-letter job")

    args = p.parse_args()

    if args.cmd == "submit":
        try:
            print("queued:", submit(args.src, args.dst))
        except QueueFull as exc:
            raise SystemExit(f"rejected (backpressure): {exc}")
    elif args.cmd == "depth":
        print(queue_depth())
    elif args.cmd == "dlq":
        for job in dead_letter.list_jobs():
            print(json.dumps(job))
    elif args.cmd == "replay":
        jobs = dead_letter.pop_all()
        for job in jobs:
            src, dst = job["payload"]["args"]
            print("replayed:", submit(src, dst))
        print(f"{len(jobs)} job(s) replayed")


if __name__ == "__main__":
    main()
