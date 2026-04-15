import pytest

@pytest.mark.asyncio
class TestTasksAPI:
    async def test_create_task(self, client):
        response = await client.post("/api/tasks", json={"title": "Buy groceries", "priority": "high", "tags": ["shopping"]})
        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "Buy groceries"
        assert data["priority"] == "high"
        assert data["status"] == "pending"
        assert data["tags"] == ["shopping"]
        assert "id" in data

    async def test_create_task_validation_error(self, client):
        response = await client.post("/api/tasks", json={})
        assert response.status_code == 422

    async def test_create_task_invalid_priority(self, client):
        response = await client.post("/api/tasks", json={"title": "Test", "priority": "super_urgent"})
        assert response.status_code == 422

    async def test_list_tasks_empty(self, client):
        response = await client.get("/api/tasks")
        assert response.status_code == 200
        assert response.json() == []

    async def test_list_tasks(self, client):
        await client.post("/api/tasks", json={"title": "Task 1"})
        await client.post("/api/tasks", json={"title": "Task 2"})
        response = await client.get("/api/tasks")
        assert len(response.json()) == 2

    async def test_list_tasks_filter_status(self, client):
        await client.post("/api/tasks", json={"title": "Task 1", "status": "pending"})
        await client.post("/api/tasks", json={"title": "Task 2", "status": "completed"})
        response = await client.get("/api/tasks?status=completed")
        data = response.json()
        assert len(data) == 1
        assert data[0]["title"] == "Task 2"

    async def test_list_tasks_filter_priority(self, client):
        await client.post("/api/tasks", json={"title": "Low", "priority": "low"})
        await client.post("/api/tasks", json={"title": "High", "priority": "high"})
        response = await client.get("/api/tasks?priority=high")
        data = response.json()
        assert len(data) == 1
        assert data[0]["title"] == "High"

    async def test_get_task(self, client):
        create = await client.post("/api/tasks", json={"title": "Test"})
        task_id = create.json()["id"]
        response = await client.get(f"/api/tasks/{task_id}")
        assert response.status_code == 200
        assert response.json()["title"] == "Test"

    async def test_get_task_not_found(self, client):
        response = await client.get("/api/tasks/999")
        assert response.status_code == 404

    async def test_update_task(self, client):
        create = await client.post("/api/tasks", json={"title": "Test"})
        task_id = create.json()["id"]
        response = await client.patch(f"/api/tasks/{task_id}", json={"title": "Updated", "status": "completed"})
        assert response.status_code == 200
        assert response.json()["title"] == "Updated"
        assert response.json()["status"] == "completed"

    async def test_update_task_not_found(self, client):
        response = await client.patch("/api/tasks/999", json={"title": "X"})
        assert response.status_code == 404

    async def test_delete_task(self, client):
        create = await client.post("/api/tasks", json={"title": "Test"})
        task_id = create.json()["id"]
        response = await client.delete(f"/api/tasks/{task_id}")
        assert response.status_code == 204
        get_resp = await client.get(f"/api/tasks/{task_id}")
        assert get_resp.status_code == 404

    async def test_delete_task_not_found(self, client):
        response = await client.delete("/api/tasks/999")
        assert response.status_code == 404
