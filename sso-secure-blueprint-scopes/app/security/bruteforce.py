import time
from collections import defaultdict

FAILED = defaultdict(list)  # {username: [timestamps]}
LOCKED_UNTIL = {}          # {username: epoch_ts}

MAX_ATTEMPTS = 5
WINDOW_SEC = 60
LOCK_SEC = 10 * 60

def is_locked(username: str) -> bool:
    return LOCKED_UNTIL.get(username, 0) > time.time()

def register_failure(username: str):
    now = time.time()
    FAILED[username] = [t for t in FAILED[username] if now - t <= WINDOW_SEC] + [now]
    if len(FAILED[username]) >= MAX_ATTEMPTS:
        LOCKED_UNTIL[username] = now + LOCK_SEC
        FAILED[username].clear()

def failures_count(username: str) -> int:
    now = time.time()
    FAILED[username] = [t for t in FAILED[username] if now - t <= WINDOW_SEC]
    return len(FAILED[username])

def reset_failures(username: str):
    FAILED.pop(username, None)
    LOCKED_UNTIL.pop(username, None)
