from celery import Celery
from celery.result import AsyncResult

from app.application.ports.task_reader import TaskReaderPort
from app.application.tasks.models import TaskSnapshot, TaskStatus


class CeleryTaskReader(TaskReaderPort):
    """
    Infrastructure adapter for reading Celery task results.

    Translates Celery-specific task metadata into the
    framework-independent application model.
    """

    def __init__(self, celery_app: Celery) -> None:
        self._celery_app = celery_app

    def get_result(self, task_id: str) -> TaskSnapshot:

        if not isinstance(task_id, str) or not task_id.strip():
            raise ValueError("task_id is required")

        async_result = AsyncResult(
            task_id,
            app=self._celery_app,
        )

        status = self._map_status(async_result.state)

        ready = status in {
            TaskStatus.SUCCESS,
            TaskStatus.FAILURE,
            TaskStatus.REVOKED,
        }

        result = (
            async_result.result
            if status is TaskStatus.SUCCESS
            else None
        )

        return TaskSnapshot(
            task_id=task_id,
            status=status,
            result=result,
            ready=ready,
        )

    @staticmethod
    def _map_status(state: str) -> TaskStatus:
        try:
            return TaskStatus(state.lower())
        except ValueError:
            return TaskStatus.UNKNOWN