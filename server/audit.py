"""Append-only audit log. Every action NullShadow Remote takes is recorded."""
import json, time, pathlib

LOG = pathlib.Path(__file__).resolve().parent.parent / "logs" / "audit.log"
LOG.parent.mkdir(exist_ok=True)


def record(event: str, **fields):
    entry = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "event": event, **fields}
    with LOG.open("a") as f:
        f.write(json.dumps(entry) + "\n")
    return entry
