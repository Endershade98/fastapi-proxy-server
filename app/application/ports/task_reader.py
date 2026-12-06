from abc import ABC, abstractmethod

from app.application.tasks.models import TaskSnapshot


class TaskReaderPort(ABC):
    """
    Outbound port for reading the state of an asynchronous task.

    Infrastructure must translate its native task representation
    into the application-level TaskSnapshot model.
    """

    @abstractmethod
    def get_result(self, task_id: str) -> TaskSnapshot:
        raise NotImplementedError