"""Append-only event record, stored as JSON Lines (a supporting technical control)."""
import json
from dataclasses import asdict, dataclass, field

SCHEMA_VERSION = 1


@dataclass(frozen=True)
class Event:
    seq: int
    schema_version: int
    time: int
    storyline: str
    type: str
    actor: str
    subject: str
    data: dict = field(default_factory=dict)

    def to_json(self):
        return json.dumps(asdict(self), sort_keys=True, separators=(",", ":"))


class EventLog:
    """Events are only ever added. Each gets the next sequence number."""

    def __init__(self):
        self._events = []

    def append(self, time, storyline, type_, actor, subject, data):
        if self._events and time < self._events[-1].time:
            raise ValueError("Events must be recorded in time order")
        event = Event(len(self._events) + 1, SCHEMA_VERSION, time, storyline,
                      type_, actor, subject, json.loads(json.dumps(data)))
        self._events.append(event)
        return event

    def __iter__(self):
        return iter(self._events)

    def __len__(self):
        return len(self._events)

    def to_jsonl(self):
        return "".join(e.to_json() + "\n" for e in self._events)

    def save(self, path):
        with open(path, "w", encoding="utf-8") as f:
            f.write(self.to_jsonl())


def read_jsonl(text):
    """Read events back, checking the schema version and the sequence."""
    events = []
    for n, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        raw = json.loads(line)
        if raw.get("schema_version") != SCHEMA_VERSION:
            raise ValueError(f"Line {n}: unsupported schema version")
        if raw.get("seq") != len(events) + 1:
            raise ValueError(f"Line {n}: event sequence is broken")
        events.append(Event(**raw))
    return events
