import threading
from datetime import datetime, timedelta
from typing import Dict, List, Optional


class SlidingWindowRateLimiter:
    """
    Thread-safe in-memory sliding window rate limiter.
    Limits actions (e.g., password reset requests) per key (email or client IP).
    """

    def __init__(self, max_requests: int = 5, window_seconds: int = 900):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._history: Dict[str, List[datetime]] = {}
        self._lock = threading.Lock()

    def is_allowed(self, key: str) -> bool:
        """Check if request is allowed under the rate limit, and record timestamp if allowed."""
        if not key:
            return True

        normalized_key = key.strip().lower()
        now = datetime.utcnow()
        cutoff = now - timedelta(seconds=self.window_seconds)

        with self._lock:
            # Filter out entries older than the sliding window
            timestamps = self._history.get(normalized_key, [])
            valid_timestamps = [t for t in timestamps if t > cutoff]

            if len(valid_timestamps) < self.max_requests:
                valid_timestamps.append(now)
                self._history[normalized_key] = valid_timestamps
                return True
            else:
                self._history[normalized_key] = valid_timestamps
                return False

    def get_retry_after(self, key: str) -> int:
        """Return the number of seconds until the earliest entry in the window expires."""
        if not key:
            return 0

        normalized_key = key.strip().lower()
        now = datetime.utcnow()
        cutoff = now - timedelta(seconds=self.window_seconds)

        with self._lock:
            timestamps = self._history.get(normalized_key, [])
            valid_timestamps = [t for t in timestamps if t > cutoff]
            if not valid_timestamps or len(valid_timestamps) < self.max_requests:
                return 0

            oldest_timestamp = min(valid_timestamps)
            retry_after = int((oldest_timestamp + timedelta(seconds=self.window_seconds) - now).total_seconds())
            return max(1, retry_after)

    def reset(self, key: Optional[str] = None):
        """Reset rate limit history for a specific key or all keys (useful in automated tests)."""
        with self._lock:
            if key:
                self._history.pop(key.strip().lower(), None)
            else:
                self._history.clear()


# Default singleton instance for password reset requests (5 requests per 15 minutes)
password_reset_limiter = SlidingWindowRateLimiter(max_requests=5, window_seconds=900)
