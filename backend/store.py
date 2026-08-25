"""In-memory call-record store.

Demo-scale only: state lives in one process's memory and is lost on restart —
matching spec.md's decision not to stand up a dedicated Postgres instance for
this demo (HubSpot is the system of record once M2 lands; this store is just
the transient state a call needs while it's in flight, plus a temporary
"calls" view before HubSpot is wired in).
"""
from __future__ import annotations

import threading
from typing import Optional

from shared.models import CallRecord


class CallStore:
    def __init__(self) -> None:
        self._calls: dict[str, CallRecord] = {}
        self._lock = threading.Lock()

    def create(self, record: CallRecord) -> CallRecord:
        with self._lock:
            self._calls[record.call_id] = record
        return record

    def get(self, call_id: str) -> Optional[CallRecord]:
        with self._lock:
            return self._calls.get(call_id)

    def upsert(self, record: CallRecord) -> CallRecord:
        with self._lock:
            self._calls[record.call_id] = record
        return record

    def list(self) -> list[CallRecord]:
        with self._lock:
            # Most recent first.
            return sorted(self._calls.values(), key=lambda c: c.started_at, reverse=True)


# One store per backend process. Fine for a single-instance demo; a real
# multi-replica deployment would need this backed by something shared
# (Redis, or just HubSpot itself as the source of truth for finished calls).
call_store = CallStore()
