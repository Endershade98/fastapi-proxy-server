from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class RateLimitResult:
    """
    Application result of a rate-limit evaluation.

    window_seconds is exposed so that the interface can communicate
    the configured rate-limit window to the client.
    """

    allowed: bool
    limit: int
    remaining: int
    retry_after_seconds: int
    window_seconds: int

    def __post_init__(self) -> None:
        if self.limit <= 0:
            raise ValueError("limit must be positive")

        if self.remaining < 0:
            raise ValueError("remaining cannot be negative")

        if self.retry_after_seconds < 0:
            raise ValueError("retry_after_seconds cannot be negative")

        if self.window_seconds <= 0:
            raise ValueError("window_seconds must be positive")