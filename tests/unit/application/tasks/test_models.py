from dataclasses import FrozenInstanceError

import pytest

from app.application.tasks.models import TaskSnapshot, TaskStatus


def test_task_snapshot_preserves_values():
    snapshot = TaskSnapshot("task-1", TaskStatus.SUCCESS, {"answer": 42}, True)

    assert snapshot.task_id == "task-1"
    assert snapshot.status is TaskStatus.SUCCESS
    assert snapshot.result == {"answer": 42}
    assert snapshot.ready is True


@pytest.mark.parametrize("task_id", ["", "   ", None])
def test_task_snapshot_rejects_missing_task_id(task_id):
    with pytest.raises(ValueError):
        TaskSnapshot(task_id, TaskStatus.PENDING, None, False)


def test_task_snapshot_requires_task_status_enum():
    with pytest.raises(TypeError):
        TaskSnapshot("task-1", "pending", None, False)


@pytest.mark.parametrize("ready", [0, 1, None, "false"])
def test_task_snapshot_requires_boolean_ready(ready):
    with pytest.raises(TypeError):
        TaskSnapshot("task-1", TaskStatus.PENDING, None, ready)


def test_task_snapshot_is_immutable():
    snapshot = TaskSnapshot("task-1", TaskStatus.PENDING, None, False)

    with pytest.raises(FrozenInstanceError):
        snapshot.ready = True


def test_task_status_values_are_framework_independent_strings():
    assert TaskStatus.PENDING.value == "pending"
    assert TaskStatus.RECEIVED.value == "received"
    assert TaskStatus.STARTED.value == "started"
    assert TaskStatus.RETRY.value == "retry"
    assert TaskStatus.SUCCESS.value == "success"
    assert TaskStatus.FAILURE.value == "failure"
    assert TaskStatus.REVOKED.value == "revoked"
    assert TaskStatus.UNKNOWN.value == "unknown"
