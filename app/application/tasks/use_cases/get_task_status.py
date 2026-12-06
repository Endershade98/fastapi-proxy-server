from dataclasses import dataclass
from typing import Any

from app.application.ports.task_reader import TaskReaderPort
from app.application.tasks.models import TaskStatus


@dataclass(frozen=True, slots=True)
class TaskStatusResult:
    """
    Application output DTO for task status queries.
    """

    task_id: str
    status: TaskStatus
    result: Any | None


class GetTaskStatusUseCase:
    """
    Retrieves and translates asynchronous task information.

    The use case does not depend on Celery or on any task broker.
    """

    def __init__(self, task_reader: TaskReaderPort) -> None:
        self._task_reader = task_reader

    def execute(self, task_id: str) -> TaskStatusResult:

        if not isinstance(task_id, str) or not task_id.strip():
            raise ValueError("task_id is required")

        snapshot = self._task_reader.get_result(task_id)

        if snapshot.task_id != task_id:
            raise ValueError(
                "Task reader returned a snapshot for a different task"
            )

        visible_result = (
            snapshot.result
            if snapshot.ready and snapshot.status is TaskStatus.SUCCESS
            else None
        )

        return TaskStatusResult(
            task_id=snapshot.task_id,
            status=snapshot.status,
            result=visible_result,
        )