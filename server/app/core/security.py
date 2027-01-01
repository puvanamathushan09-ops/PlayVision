"""Security helpers: Argon2id hashing, token hashing, email normalization, rate limiting."""

from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
import hashlib
import secrets
from threading import Lock
import time

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

_password_hasher = PasswordHasher()
# Precomputed dummy Argon2id hash used when an email is not found to reduce timing differences.
_DUMMY_PASSWORD_HASH = _password_hasher.hash("playvision-dummy-password-000")


def normalize_email(email: str) -> str:
    """Return a canonical lowercased, trimmed email address."""
    return email.strip().lower()


def hash_password(password: str) -> str:
    """Hash a plain-text password with Argon2id."""
    return _password_hasher.hash(password)


def verify_password(password_hash: str, plain_password: str) -> bool:
    """Verify a plain-text password against an Argon2id hash."""
    try:
        return _password_hasher.verify(password_hash, plain_password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def verify_password_dummy(plain_password: str) -> None:
    """Execute a dummy Argon2id verification when a coach account does not exist."""
    verify_password(_DUMMY_PASSWORD_HASH, plain_password)


def generate_token(num_bytes: int = 32) -> str:
    """Generate a high-entropy URL-safe opaque token."""
    return secrets.token_urlsafe(num_bytes)


def hash_token(raw_token: str) -> str:
    """Return the hex-encoded SHA-256 hash of a raw session token."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def tokens_match(first: str, second: str) -> bool:
    """Compare two secrets using constant-time equality."""
    return secrets.compare_digest(first, second)


def utc_now() -> datetime:
    """Return current UTC datetime."""
    return datetime.now(timezone.utc)


def format_utc_iso(dt: datetime) -> str:
    """Format a UTC datetime as ISO-8601 ending with 'Z'."""
    return dt.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_utc_iso(value: str) -> datetime:
    """Parse an ISO-8601 UTC timestamp string (supporting trailing 'Z')."""
    normalized = value[:-1] + "+00:00" if value.endswith("Z") else value
    parsed = datetime.fromisoformat(normalized)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def compute_session_expiry(ttl_hours: int) -> str:
    """Return a future UTC ISO-8601 expiration timestamp."""
    return format_utc_iso(utc_now() + timedelta(hours=ttl_hours))


class LoginRateLimiter:
    """Simple in-memory sliding-window rate limiter for login abuse protection.

    Note: Suitable for single-instance MVP deployments; move to a shared store
    (e.g., Redis) if deploying multiple backend workers.
    """

    def __init__(self, max_attempts: int = 5, window_seconds: int = 60) -> None:
        self._max_attempts = max_attempts
        self._window_seconds = window_seconds
        self._attempts: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def _prune(self, key: str, now: float) -> deque[float]:
        bucket = self._attempts[key]
        cutoff = now - self._window_seconds
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        return bucket

    def is_limited(self, key: str) -> bool:
        now = time.monotonic()
        with self._lock:
            bucket = self._prune(key, now)
            return len(bucket) >= self._max_attempts

    def record_failure(self, key: str) -> None:
        now = time.monotonic()
        with self._lock:
            bucket = self._prune(key, now)
            bucket.append(now)

    def reset(self, key: str | None = None) -> None:
        with self._lock:
            if key is None:
                self._attempts.clear()
            else:
                self._attempts.pop(key, None)
