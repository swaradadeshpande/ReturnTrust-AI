"""
throttle.py
-----------
A small in-memory brute-force guard for the login endpoint: after N failed
attempts for the same (client IP, email) within the window, further attempts
are rejected with 429 until the window passes.

Honest limits: state is per-process (a multi-worker deployment would need a
shared store such as Redis), and it resets on restart.
"""

import threading
import time

from app.config import LOGIN_LOCKOUT_MINUTES, LOGIN_MAX_ATTEMPTS


class LoginThrottle:
    def __init__(self, max_attempts: int = LOGIN_MAX_ATTEMPTS, window_minutes: int = LOGIN_LOCKOUT_MINUTES):
        self.max_attempts = max_attempts
        self.window = window_minutes * 60
        self._failures: dict[tuple[str, str], list[float]] = {}
        self._lock = threading.Lock()

    @staticmethod
    def _key(ip: str, email: str) -> tuple[str, str]:
        return (ip or "unknown", (email or "").strip().lower())

    def _prune(self, key):
        cutoff = time.time() - self.window
        self._failures[key] = [t for t in self._failures.get(key, []) if t > cutoff]

    def retry_after(self, ip: str, email: str) -> int:
        """Seconds the caller must wait, or 0 if allowed."""
        key = self._key(ip, email)
        with self._lock:
            self._prune(key)
            attempts = self._failures.get(key, [])
            if len(attempts) >= self.max_attempts:
                return max(1, int(attempts[0] + self.window - time.time()))
            return 0

    def record_failure(self, ip: str, email: str) -> None:
        key = self._key(ip, email)
        with self._lock:
            self._prune(key)
            self._failures.setdefault(key, []).append(time.time())

    def reset(self, ip: str, email: str) -> None:
        with self._lock:
            self._failures.pop(self._key(ip, email), None)

    def clear_all(self) -> None:
        with self._lock:
            self._failures.clear()


login_throttle = LoginThrottle()
