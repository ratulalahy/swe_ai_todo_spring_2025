import pytest
from datetime import datetime, date
from pydantic import ValidationError
from app.schemas.task import TaskCreate, TaskUpdate, TaskResponse

class TestTaskCreate:
    def test_valid_task(self):
        task = TaskCreate(title="Buy groceries", priority="medium")
        assert task.title == "Buy groceries"
        assert task.priority == "medium"
        assert task.status == "pending"
    def test_title_required(self):
        with pytest.raises(ValidationError):
            TaskCreate()
    def test_title_min_length(self):
        with pytest.raises(ValidationError):
            TaskCreate(title="")
    def test_title_max_length(self):
        with pytest.raises(ValidationError):
            TaskCreate(title="x" * 256)
    def test_invalid_status(self):
        with pytest.raises(ValidationError):
            TaskCreate(title="Test", status="invalid")
    def test_invalid_priority(self):
        with pytest.raises(ValidationError):
            TaskCreate(title="Test", priority="super_urgent")
    def test_tags_default_empty(self):
        task = TaskCreate(title="Test")
        assert task.tags == []
    def test_tags_list(self):
        task = TaskCreate(title="Test", tags=["school", "urgent"])
        assert task.tags == ["school", "urgent"]
    def test_due_date_optional(self):
        task = TaskCreate(title="Test")
        assert task.due_date is None
    def test_due_date_accepted(self):
        task = TaskCreate(title="Test", due_date=date(2026, 5, 1))
        assert task.due_date == date(2026, 5, 1)

class TestTaskUpdate:
    def test_all_fields_optional(self):
        update = TaskUpdate()
        assert update.title is None
    def test_partial_update(self):
        update = TaskUpdate(status="completed")
        assert update.status == "completed"
        assert update.title is None

class TestTaskResponse:
    def test_from_dict(self):
        data = {"id": 1, "title": "Test", "description": None, "status": "pending", "priority": "medium", "due_date": None, "tags": [], "created_at": datetime(2026, 4, 15), "updated_at": datetime(2026, 4, 15)}
        resp = TaskResponse(**data)
        assert resp.id == 1
