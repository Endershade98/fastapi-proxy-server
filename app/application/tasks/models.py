from dataclasses import dataclass
from enum import StrEnum
from typing import Any


class TaskStatus(StrEnum):
    PENDING = "pending"
    RECEIVED = "received"
    STARTED = "started"
    RETRY = "retry"
    SUCCESS = "success"
    FAILURE = "failure"
    REVOKED = "revoked"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class TaskSnapshot:
    """
    Framework-independent snapshot of an asynchronous task.
    """

    task_id: str
    status: TaskStatus
    result: Any | None
    ready: bool

    def __post_init__(self) -> None:
        if not isinstance(self.task_id, str) or not self.task_id.strip():
            raise ValueError("task_id is required")

        if not isinstance(self.status, TaskStatus):
            raise TypeError("status must be a TaskStatus")

        if not isinstance(self.ready, bool):
            raise TypeError("ready must be a boolean")