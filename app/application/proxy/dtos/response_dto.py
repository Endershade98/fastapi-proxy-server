from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class ProxyResponseDTO:
    """Application output DTO for a proxy request."""

    url: str
    data: Any
    from_cache: bool