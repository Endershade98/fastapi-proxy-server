from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ProxyRequestDTO:
    """
    Application input DTO for a proxy request.

    HTTP-specific validation remains in the Interfaces layer.
    """

    url: str
    ttl_seconds: int = 60

    def __post_init__(self) -> None:
        if not isinstance(self.url, str) or not self.url.strip():
            raise ValueError("url is required")

        if (
            isinstance(self.ttl_seconds, bool)
            or not isinstance(self.ttl_seconds, int)
            or self.ttl_seconds <= 0
        ):
            raise ValueError("ttl_seconds must be a positive integer")