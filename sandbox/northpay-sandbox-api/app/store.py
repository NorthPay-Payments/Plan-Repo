"""In-memory store. GAP: no persistence, no audit log, no locking."""
PAYMENTS: dict[str, dict] = {}
