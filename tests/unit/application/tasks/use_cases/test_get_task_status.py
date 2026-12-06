import pytest

from app.application.tasks.models import TaskSnapshot, TaskStatus
from app.application.tasks.use_cases.get_task_status import (
    GetTaskStatusUseCase,
    TaskStatusResult,
)
from app.application.tasks.use_cases.get_task_status import GetTaskStatusUseCase


class FakeTaskReader:
    def __init__(self, snapshot):
        self.snapshot = snapshot
        self.calls = []

    def get_result(self, task_id):
        self.calls.append(task_id)
        return self.snapshot


def test_returns_pending_task_without_result():
    reader = FakeTaskReader(TaskSnapshot("task-1", TaskStatus.PENDING, None, False))

    result = GetTaskStatusUseCase(reader).execute("task-1")

    assert result == TaskStatusResult("task-1", TaskStatus.PENDING, None)
    assert reader.calls == ["task-1"]


@pytest.mark.parametrize(
    "status",
    [
        TaskStatus.RECEIVED,
        TaskStatus.STARTED,
        TaskStatus.RETRY,
        TaskStatus.FAILURE,
        TaskStatus.REVOKED,
        TaskStatus.UNKNOWN,
    ],
)
def test_does_not_expose_result_for_non_success_statuses_even_if_ready(status):
    reader = FakeTaskReader(
        TaskSnapshot("task-1", status, {"private": "data"}, True)
    )

    result = GetTaskStatusUseCase(reader).execute("task-1")

    assert result.status is status
    assert result.result is None


def test_does_not_expose_result_when_success_is_not_ready():
    reader = FakeTaskReader(
        TaskSnapshot("task-1", TaskStatus.SUCCESS, {"value": 42}, False)
    )

    result = GetTaskStatusUseCase(reader).execute("task-1")

    assert result.status is TaskStatus.SUCCESS
    assert result.result is None


def test_exposes_result_only_for_ready_successful_task():
    reader = FakeTaskReader(
        TaskSnapshot("task-1", TaskStatus.SUCCESS, {"value": 42}, True)
    )

    result = GetTaskStatusUseCase(reader).execute("task-1")

    assert result.task_id == "task-1"
    assert result.status is TaskStatus.SUCCESS
    assert result.result == {"value": 42}


@pytest.mark.parametrize("task_id", ["", "   ", None])
def test_rejects_empty_task_id_before_calling_reader(task_id):
    reader = FakeTaskReader(TaskSnapshot("valid-id", TaskStatus.PENDING, None, False))

    with pytest.raises(ValueError, match="task_id is required"):
        GetTaskStatusUseCase(reader).execute(task_id)

    assert reader.calls == []


def test_rejects_snapshot_for_different_task_id():
    reader = FakeTaskReader(TaskSnapshot("other-id", TaskStatus.PENDING, None, False))

    with pytest.raises(ValueError, match="different task"):
        GetTaskStatusUseCase(reader).execute("requested-id")


def test_propagates_reader_failure():
    class FailingReader:
        def get_result(self, task_id):
            raise RuntimeError("task backend unavailable")

    with pytest.raises(RuntimeError, match="task backend unavailable"):
        GetTaskStatusUseCase(FailingReader()).execute("task-1")
