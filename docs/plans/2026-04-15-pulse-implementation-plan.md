# Pulse — Life Dashboard Todo App Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a modular widget-based life dashboard (todo + habits + custom metrics + analytics) for students, with FastAPI backend and React frontend.

**Architecture:** Local-first React SPA with drag-and-drop widget dashboard, backed by FastAPI REST API. IndexedDB for instant local storage, SQLite for backend dev. TDD throughout.

**Tech Stack:** FastAPI, SQLAlchemy, Alembic, Pydantic v2, Pytest, React 18, TypeScript, Vite, Tailwind CSS, Zustand, react-grid-layout, Recharts, Framer Motion, Dexie.js, Web Speech API, Vitest, Playwright

**Design Doc:** `docs/plans/2026-04-15-pulse-todo-app-design.md`

---

## Task 1: Backend Project Scaffolding

**Files:**
- Create: `backend/requirements.txt`
- Create: `backend/app/__init__.py`
- Create: `backend/app/main.py`
- Create: `backend/app/core/__init__.py`
- Create: `backend/app/core/config.py`
- Create: `backend/app/core/database.py`
- Create: `backend/app/api/__init__.py`
- Create: `backend/app/models/__init__.py`
- Create: `backend/app/schemas/__init__.py`
- Create: `backend/app/services/__init__.py`
- Create: `backend/tests/__init__.py`
- Create: `backend/tests/conftest.py`

**Step 1: Create requirements.txt**

```
fastapi==0.115.0
uvicorn[standard]==0.30.0
sqlalchemy==2.0.35
alembic==1.13.2
pydantic==2.9.0
pydantic-settings==2.5.0
httpx==0.27.0
pytest==8.3.0
pytest-asyncio==0.24.0
aiosqlite==0.20.0
```

**Step 2: Create core config**

```python
# backend/app/core/config.py
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    APP_NAME: str = "Pulse"
    DATABASE_URL: str = "sqlite+aiosqlite:///./pulse.db"
    TEST_DATABASE_URL: str = "sqlite+aiosqlite:///./test_pulse.db"

settings = Settings()
```

**Step 3: Create database setup**

```python
# backend/app/core/database.py
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings

engine = create_async_engine(settings.DATABASE_URL, echo=False)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

class Base(DeclarativeBase):
    pass

async def get_db():
    async with async_session() as session:
        yield session

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
```

**Step 4: Create FastAPI app entry point**

```python
# backend/app/main.py
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.database import init_db

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield

app = FastAPI(title="Pulse API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/health")
async def health_check():
    return {"status": "healthy", "app": "Pulse"}
```

**Step 5: Create test conftest with test DB fixture**

```python
# backend/tests/conftest.py
import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from app.core.database import Base, get_db
from app.main import app

TEST_DATABASE_URL = "sqlite+aiosqlite:///./test_pulse.db"

test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
test_session = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)

@pytest.fixture(autouse=True)
async def setup_db():
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

@pytest.fixture
async def db():
    async with test_session() as session:
        yield session

@pytest.fixture
async def client():
    async def override_get_db():
        async with test_session() as session:
            yield session
    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()
```

**Step 6: Create all `__init__.py` files (empty)**

Empty files for: `backend/app/__init__.py`, `backend/app/core/__init__.py`, `backend/app/api/__init__.py`, `backend/app/models/__init__.py`, `backend/app/schemas/__init__.py`, `backend/app/services/__init__.py`, `backend/tests/__init__.py`

**Step 7: Write test for health endpoint**

```python
# backend/tests/test_health.py
import pytest

@pytest.mark.asyncio
async def test_health_check(client):
    response = await client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["app"] == "Pulse"
```

**Step 8: Install dependencies and run test**

```bash
cd backend && pip install -r requirements.txt
pytest tests/test_health.py -v
```

Expected: PASS

**Step 9: Commit**

```bash
git add backend/
git commit -m "feat: scaffold backend with FastAPI, SQLAlchemy, test infrastructure"
```

---

## Task 2: Task Model, Schemas & Validation

**Files:**
- Create: `backend/app/models/task.py`
- Modify: `backend/app/models/__init__.py`
- Create: `backend/app/schemas/task.py`
- Create: `backend/tests/test_schemas/`
- Create: `backend/tests/test_schemas/__init__.py`
- Create: `backend/tests/test_schemas/test_task_schema.py`

**Step 1: Write failing test for task schemas**

```python
# backend/tests/test_schemas/test_task_schema.py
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
        data = {
            "id": 1,
            "title": "Test",
            "description": None,
            "status": "pending",
            "priority": "medium",
            "due_date": None,
            "tags": [],
            "created_at": datetime(2026, 4, 15),
            "updated_at": datetime(2026, 4, 15),
        }
        resp = TaskResponse(**data)
        assert resp.id == 1
```

**Step 2: Run test to verify it fails**

```bash
cd backend && pytest tests/test_schemas/test_task_schema.py -v
```

Expected: FAIL (ImportError — schemas don't exist yet)

**Step 3: Create Task model**

```python
# backend/app/models/task.py
from datetime import datetime, date
from sqlalchemy import String, Text, Enum, Date, DateTime, JSON
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base

class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        Enum("pending", "in_progress", "completed", name="task_status"),
        default="pending",
    )
    priority: Mapped[str] = mapped_column(
        Enum("low", "medium", "high", "urgent", name="task_priority"),
        default="medium",
    )
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    tags: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
```

**Step 4: Update models __init__.py**

```python
# backend/app/models/__init__.py
from app.models.task import Task
```

**Step 5: Create Task Pydantic schemas**

```python
# backend/app/schemas/task.py
from datetime import datetime, date
from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum

class TaskStatus(str, Enum):
    pending = "pending"
    in_progress = "in_progress"
    completed = "completed"

class TaskPriority(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    urgent = "urgent"

class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    status: TaskStatus = TaskStatus.pending
    priority: TaskPriority = TaskPriority.medium
    due_date: Optional[date] = None
    tags: list[str] = Field(default_factory=list)

class TaskUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    due_date: Optional[date] = None
    tags: Optional[list[str]] = None

class TaskResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    status: TaskStatus
    priority: TaskPriority
    due_date: Optional[date]
    tags: list[str]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
```

**Step 6: Run tests to verify they pass**

```bash
cd backend && pytest tests/test_schemas/test_task_schema.py -v
```

Expected: All PASS

**Step 7: Commit**

```bash
git add backend/app/models/ backend/app/schemas/ backend/tests/test_schemas/
git commit -m "feat: add Task model and Pydantic schemas with validation"
```

---

## Task 3: Tasks API Endpoints (TDD)

**Files:**
- Create: `backend/app/services/task_service.py`
- Create: `backend/app/api/tasks.py`
- Modify: `backend/app/main.py` (register router)
- Create: `backend/tests/test_api/__init__.py`
- Create: `backend/tests/test_api/test_tasks.py`

**Step 1: Write failing tests for task API**

```python
# backend/tests/test_api/test_tasks.py
import pytest

@pytest.mark.asyncio
class TestTasksAPI:
    async def test_create_task(self, client):
        response = await client.post("/api/tasks", json={
            "title": "Buy groceries",
            "priority": "high",
            "tags": ["shopping"]
        })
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
        response = await client.post("/api/tasks", json={
            "title": "Test",
            "priority": "super_urgent"
        })
        assert response.status_code == 422

    async def test_list_tasks_empty(self, client):
        response = await client.get("/api/tasks")
        assert response.status_code == 200
        assert response.json() == []

    async def test_list_tasks(self, client):
        await client.post("/api/tasks", json={"title": "Task 1"})
        await client.post("/api/tasks", json={"title": "Task 2"})
        response = await client.get("/api/tasks")
        assert response.status_code == 200
        assert len(response.json()) == 2

    async def test_list_tasks_filter_status(self, client):
        await client.post("/api/tasks", json={"title": "Task 1", "status": "pending"})
        await client.post("/api/tasks", json={"title": "Task 2", "status": "completed"})
        response = await client.get("/api/tasks?status=completed")
        assert response.status_code == 200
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
        response = await client.patch(f"/api/tasks/{task_id}", json={
            "title": "Updated",
            "status": "completed"
        })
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
```

**Step 2: Run tests to verify they fail**

```bash
cd backend && pytest tests/test_api/test_tasks.py -v
```

Expected: FAIL

**Step 3: Create task service**

```python
# backend/app/services/task_service.py
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from app.models.task import Task
from app.schemas.task import TaskCreate, TaskUpdate

async def create_task(db: AsyncSession, data: TaskCreate) -> Task:
    task = Task(**data.model_dump())
    db.add(task)
    await db.commit()
    await db.refresh(task)
    return task

async def get_tasks(
    db: AsyncSession,
    status: Optional[str] = None,
    priority: Optional[str] = None,
) -> list[Task]:
    query = select(Task)
    if status:
        query = query.where(Task.status == status)
    if priority:
        query = query.where(Task.priority == priority)
    query = query.order_by(Task.created_at.desc())
    result = await db.execute(query)
    return list(result.scalars().all())

async def get_task(db: AsyncSession, task_id: int) -> Optional[Task]:
    return await db.get(Task, task_id)

async def update_task(db: AsyncSession, task_id: int, data: TaskUpdate) -> Optional[Task]:
    task = await db.get(Task, task_id)
    if not task:
        return None
    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(task, field, value)
    await db.commit()
    await db.refresh(task)
    return task

async def delete_task(db: AsyncSession, task_id: int) -> bool:
    task = await db.get(Task, task_id)
    if not task:
        return False
    await db.delete(task)
    await db.commit()
    return True
```

**Step 4: Create tasks router**

```python
# backend/app/api/tasks.py
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from app.core.database import get_db
from app.schemas.task import TaskCreate, TaskUpdate, TaskResponse, TaskStatus, TaskPriority
from app.services import task_service

router = APIRouter(prefix="/api/tasks", tags=["tasks"])

@router.post("", response_model=TaskResponse, status_code=201)
async def create_task(data: TaskCreate, db: AsyncSession = Depends(get_db)):
    return await task_service.create_task(db, data)

@router.get("", response_model=list[TaskResponse])
async def list_tasks(
    status: Optional[TaskStatus] = Query(None),
    priority: Optional[TaskPriority] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    return await task_service.get_tasks(db, status=status, priority=priority)

@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(task_id: int, db: AsyncSession = Depends(get_db)):
    task = await task_service.get_task(db, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task

@router.patch("/{task_id}", response_model=TaskResponse)
async def update_task(task_id: int, data: TaskUpdate, db: AsyncSession = Depends(get_db)):
    task = await task_service.update_task(db, task_id, data)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task

@router.delete("/{task_id}", status_code=204)
async def delete_task(task_id: int, db: AsyncSession = Depends(get_db)):
    deleted = await task_service.delete_task(db, task_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Task not found")
```

**Step 5: Register router in main.py**

Add to `backend/app/main.py` after CORS middleware:

```python
from app.api.tasks import router as tasks_router
app.include_router(tasks_router)
```

**Step 6: Run tests**

```bash
cd backend && pytest tests/test_api/test_tasks.py -v
```

Expected: All PASS

**Step 7: Commit**

```bash
git add backend/
git commit -m "feat: add Tasks CRUD API with filtering, validation, and tests"
```

---

## Task 4: Habit Model, Schemas & API (TDD)

**Files:**
- Create: `backend/app/models/habit.py`
- Modify: `backend/app/models/__init__.py`
- Create: `backend/app/schemas/habit.py`
- Create: `backend/app/services/habit_service.py`
- Create: `backend/app/api/habits.py`
- Modify: `backend/app/main.py` (register router)
- Create: `backend/tests/test_schemas/test_habit_schema.py`
- Create: `backend/tests/test_api/test_habits.py`

**Step 1: Write failing schema tests**

```python
# backend/tests/test_schemas/test_habit_schema.py
import pytest
from pydantic import ValidationError

from app.schemas.habit import HabitCreate, HabitLogCreate

class TestHabitCreate:
    def test_valid_habit(self):
        habit = HabitCreate(title="Drink water", frequency="daily", target_value=8, unit="glasses")
        assert habit.title == "Drink water"
        assert habit.frequency == "daily"

    def test_title_required(self):
        with pytest.raises(ValidationError):
            HabitCreate(frequency="daily")

    def test_invalid_frequency(self):
        with pytest.raises(ValidationError):
            HabitCreate(title="Test", frequency="hourly")

    def test_target_value_positive(self):
        with pytest.raises(ValidationError):
            HabitCreate(title="Test", frequency="daily", target_value=-1)

class TestHabitLogCreate:
    def test_valid_log(self):
        log = HabitLogCreate(value=5)
        assert log.value == 5

    def test_value_required(self):
        with pytest.raises(ValidationError):
            HabitLogCreate()
```

**Step 2: Run test to verify it fails**

```bash
cd backend && pytest tests/test_schemas/test_habit_schema.py -v
```

Expected: FAIL

**Step 3: Create Habit and HabitLog models**

```python
# backend/app/models/habit.py
from datetime import datetime, date
from sqlalchemy import String, Text, Enum, Integer, Float, Date, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

class Habit(Base):
    __tablename__ = "habits"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    frequency: Mapped[str] = mapped_column(
        Enum("daily", "weekly", "custom", name="habit_frequency"),
        default="daily",
    )
    target_value: Mapped[float] = mapped_column(Float, default=1.0)
    unit: Mapped[str | None] = mapped_column(String(50), nullable=True)
    color: Mapped[str | None] = mapped_column(String(7), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    logs: Mapped[list["HabitLog"]] = relationship(back_populates="habit", cascade="all, delete-orphan")

class HabitLog(Base):
    __tablename__ = "habit_logs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    habit_id: Mapped[int] = mapped_column(ForeignKey("habits.id"), nullable=False)
    date: Mapped[date] = mapped_column(Date, nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    habit: Mapped["Habit"] = relationship(back_populates="logs")
```

**Step 4: Create Habit Pydantic schemas**

```python
# backend/app/schemas/habit.py
from datetime import datetime, date
from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum

class HabitFrequency(str, Enum):
    daily = "daily"
    weekly = "weekly"
    custom = "custom"

class HabitCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    frequency: HabitFrequency = HabitFrequency.daily
    target_value: float = Field(default=1.0, gt=0)
    unit: Optional[str] = Field(None, max_length=50)
    color: Optional[str] = Field(None, pattern=r"^#[0-9a-fA-F]{6}$")

class HabitUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    frequency: Optional[HabitFrequency] = None
    target_value: Optional[float] = Field(None, gt=0)
    unit: Optional[str] = Field(None, max_length=50)
    color: Optional[str] = Field(None, pattern=r"^#[0-9a-fA-F]{6}$")

class HabitResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    frequency: HabitFrequency
    target_value: float
    unit: Optional[str]
    color: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}

class HabitLogCreate(BaseModel):
    value: float = Field(...)
    date: Optional[date] = None  # defaults to today in service
    notes: Optional[str] = None

class HabitLogResponse(BaseModel):
    id: int
    habit_id: int
    date: date
    value: float
    notes: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}
```

**Step 5: Update models __init__.py**

```python
# backend/app/models/__init__.py
from app.models.task import Task
from app.models.habit import Habit, HabitLog
```

**Step 6: Run schema tests**

```bash
cd backend && pytest tests/test_schemas/test_habit_schema.py -v
```

Expected: All PASS

**Step 7: Write failing API tests**

```python
# backend/tests/test_api/test_habits.py
import pytest
from datetime import date

@pytest.mark.asyncio
class TestHabitsAPI:
    async def test_create_habit(self, client):
        response = await client.post("/api/habits", json={
            "title": "Drink water",
            "frequency": "daily",
            "target_value": 8,
            "unit": "glasses",
            "color": "#3B82F6"
        })
        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "Drink water"
        assert data["target_value"] == 8.0

    async def test_list_habits(self, client):
        await client.post("/api/habits", json={"title": "Habit 1"})
        await client.post("/api/habits", json={"title": "Habit 2"})
        response = await client.get("/api/habits")
        assert response.status_code == 200
        assert len(response.json()) == 2

    async def test_get_habit(self, client):
        create = await client.post("/api/habits", json={"title": "Test"})
        habit_id = create.json()["id"]
        response = await client.get(f"/api/habits/{habit_id}")
        assert response.status_code == 200

    async def test_get_habit_not_found(self, client):
        response = await client.get("/api/habits/999")
        assert response.status_code == 404

    async def test_update_habit(self, client):
        create = await client.post("/api/habits", json={"title": "Test"})
        habit_id = create.json()["id"]
        response = await client.patch(f"/api/habits/{habit_id}", json={"title": "Updated"})
        assert response.status_code == 200
        assert response.json()["title"] == "Updated"

    async def test_delete_habit(self, client):
        create = await client.post("/api/habits", json={"title": "Test"})
        habit_id = create.json()["id"]
        response = await client.delete(f"/api/habits/{habit_id}")
        assert response.status_code == 204

    async def test_log_habit(self, client):
        create = await client.post("/api/habits", json={"title": "Water"})
        habit_id = create.json()["id"]
        response = await client.post(f"/api/habits/{habit_id}/log", json={
            "value": 6,
            "date": "2026-04-15",
            "notes": "Not enough today"
        })
        assert response.status_code == 201
        data = response.json()
        assert data["value"] == 6.0
        assert data["habit_id"] == habit_id

    async def test_get_habit_logs(self, client):
        create = await client.post("/api/habits", json={"title": "Water"})
        habit_id = create.json()["id"]
        await client.post(f"/api/habits/{habit_id}/log", json={"value": 5, "date": "2026-04-14"})
        await client.post(f"/api/habits/{habit_id}/log", json={"value": 8, "date": "2026-04-15"})
        response = await client.get(f"/api/habits/{habit_id}/logs")
        assert response.status_code == 200
        assert len(response.json()) == 2

    async def test_log_habit_not_found(self, client):
        response = await client.post("/api/habits/999/log", json={"value": 1})
        assert response.status_code == 404
```

**Step 8: Create habit service**

```python
# backend/app/services/habit_service.py
from datetime import date as date_type
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from app.models.habit import Habit, HabitLog
from app.schemas.habit import HabitCreate, HabitUpdate, HabitLogCreate

async def create_habit(db: AsyncSession, data: HabitCreate) -> Habit:
    habit = Habit(**data.model_dump())
    db.add(habit)
    await db.commit()
    await db.refresh(habit)
    return habit

async def get_habits(db: AsyncSession) -> list[Habit]:
    result = await db.execute(select(Habit).order_by(Habit.created_at.desc()))
    return list(result.scalars().all())

async def get_habit(db: AsyncSession, habit_id: int) -> Optional[Habit]:
    return await db.get(Habit, habit_id)

async def update_habit(db: AsyncSession, habit_id: int, data: HabitUpdate) -> Optional[Habit]:
    habit = await db.get(Habit, habit_id)
    if not habit:
        return None
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(habit, field, value)
    await db.commit()
    await db.refresh(habit)
    return habit

async def delete_habit(db: AsyncSession, habit_id: int) -> bool:
    habit = await db.get(Habit, habit_id)
    if not habit:
        return False
    await db.delete(habit)
    await db.commit()
    return True

async def create_habit_log(db: AsyncSession, habit_id: int, data: HabitLogCreate) -> Optional[HabitLog]:
    habit = await db.get(Habit, habit_id)
    if not habit:
        return None
    log = HabitLog(
        habit_id=habit_id,
        value=data.value,
        date=data.date or date_type.today(),
        notes=data.notes,
    )
    db.add(log)
    await db.commit()
    await db.refresh(log)
    return log

async def get_habit_logs(
    db: AsyncSession,
    habit_id: int,
    start_date: Optional[date_type] = None,
    end_date: Optional[date_type] = None,
) -> list[HabitLog]:
    query = select(HabitLog).where(HabitLog.habit_id == habit_id)
    if start_date:
        query = query.where(HabitLog.date >= start_date)
    if end_date:
        query = query.where(HabitLog.date <= end_date)
    query = query.order_by(HabitLog.date.desc())
    result = await db.execute(query)
    return list(result.scalars().all())
```

**Step 9: Create habits router**

```python
# backend/app/api/habits.py
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from app.core.database import get_db
from app.schemas.habit import HabitCreate, HabitUpdate, HabitResponse, HabitLogCreate, HabitLogResponse
from app.services import habit_service

router = APIRouter(prefix="/api/habits", tags=["habits"])

@router.post("", response_model=HabitResponse, status_code=201)
async def create_habit(data: HabitCreate, db: AsyncSession = Depends(get_db)):
    return await habit_service.create_habit(db, data)

@router.get("", response_model=list[HabitResponse])
async def list_habits(db: AsyncSession = Depends(get_db)):
    return await habit_service.get_habits(db)

@router.get("/{habit_id}", response_model=HabitResponse)
async def get_habit(habit_id: int, db: AsyncSession = Depends(get_db)):
    habit = await habit_service.get_habit(db, habit_id)
    if not habit:
        raise HTTPException(status_code=404, detail="Habit not found")
    return habit

@router.patch("/{habit_id}", response_model=HabitResponse)
async def update_habit(habit_id: int, data: HabitUpdate, db: AsyncSession = Depends(get_db)):
    habit = await habit_service.update_habit(db, habit_id, data)
    if not habit:
        raise HTTPException(status_code=404, detail="Habit not found")
    return habit

@router.delete("/{habit_id}", status_code=204)
async def delete_habit(habit_id: int, db: AsyncSession = Depends(get_db)):
    deleted = await habit_service.delete_habit(db, habit_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Habit not found")

@router.post("/{habit_id}/log", response_model=HabitLogResponse, status_code=201)
async def log_habit(habit_id: int, data: HabitLogCreate, db: AsyncSession = Depends(get_db)):
    log = await habit_service.create_habit_log(db, habit_id, data)
    if not log:
        raise HTTPException(status_code=404, detail="Habit not found")
    return log

@router.get("/{habit_id}/logs", response_model=list[HabitLogResponse])
async def get_habit_logs(
    habit_id: int,
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    return await habit_service.get_habit_logs(db, habit_id, start_date, end_date)
```

**Step 10: Register router in main.py**

Add to `backend/app/main.py`:

```python
from app.api.habits import router as habits_router
app.include_router(habits_router)
```

**Step 11: Run all tests**

```bash
cd backend && pytest tests/ -v
```

Expected: All PASS

**Step 12: Commit**

```bash
git add backend/
git commit -m "feat: add Habits CRUD + logging API with validation and tests"
```

---

## Task 5: Custom Metrics Model, Schemas & API (TDD)

**Files:**
- Create: `backend/app/models/metric.py`
- Modify: `backend/app/models/__init__.py`
- Create: `backend/app/schemas/metric.py`
- Create: `backend/app/services/metric_service.py`
- Create: `backend/app/api/metrics.py`
- Modify: `backend/app/main.py` (register router)
- Create: `backend/tests/test_schemas/test_metric_schema.py`
- Create: `backend/tests/test_api/test_metrics.py`

**Step 1: Write failing schema tests**

```python
# backend/tests/test_schemas/test_metric_schema.py
import pytest
from pydantic import ValidationError

from app.schemas.metric import MetricCreate, MetricLogCreate

class TestMetricCreate:
    def test_valid_metric(self):
        metric = MetricCreate(title="Sleep", unit="hours", category="wellness")
        assert metric.title == "Sleep"

    def test_title_required(self):
        with pytest.raises(ValidationError):
            MetricCreate()

class TestMetricLogCreate:
    def test_valid_log(self):
        log = MetricLogCreate(value=7.5)
        assert log.value == 7.5

    def test_value_required(self):
        with pytest.raises(ValidationError):
            MetricLogCreate()
```

**Step 2: Run to verify fail, then implement**

Model, schema, service, and router follow the same pattern as Habits. Key differences:

```python
# backend/app/models/metric.py
from datetime import datetime, date
from sqlalchemy import String, Text, Float, Date, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

class CustomMetric(Base):
    __tablename__ = "custom_metrics"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    unit: Mapped[str | None] = mapped_column(String(50), nullable=True)
    category: Mapped[str | None] = mapped_column(String(100), nullable=True)
    color: Mapped[str | None] = mapped_column(String(7), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    logs: Mapped[list["MetricLog"]] = relationship(back_populates="metric", cascade="all, delete-orphan")

class MetricLog(Base):
    __tablename__ = "metric_logs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    metric_id: Mapped[int] = mapped_column(ForeignKey("custom_metrics.id"), nullable=False)
    date: Mapped[date] = mapped_column(Date, nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    metric: Mapped["CustomMetric"] = relationship(back_populates="logs")
```

```python
# backend/app/schemas/metric.py
from datetime import datetime, date
from pydantic import BaseModel, Field
from typing import Optional

class MetricCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    unit: Optional[str] = Field(None, max_length=50)
    category: Optional[str] = Field(None, max_length=100)
    color: Optional[str] = Field(None, pattern=r"^#[0-9a-fA-F]{6}$")

class MetricUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    unit: Optional[str] = Field(None, max_length=50)
    category: Optional[str] = Field(None, max_length=100)
    color: Optional[str] = Field(None, pattern=r"^#[0-9a-fA-F]{6}$")

class MetricResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    unit: Optional[str]
    category: Optional[str]
    color: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}

class MetricLogCreate(BaseModel):
    value: float = Field(...)
    date: Optional[date] = None
    notes: Optional[str] = None

class MetricLogResponse(BaseModel):
    id: int
    metric_id: int
    date: date
    value: float
    notes: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}
```

**Step 3: Write API tests** (same pattern as habits — CRUD + log + get logs)

```python
# backend/tests/test_api/test_metrics.py
import pytest

@pytest.mark.asyncio
class TestMetricsAPI:
    async def test_create_metric(self, client):
        response = await client.post("/api/metrics", json={
            "title": "Sleep hours",
            "unit": "hours",
            "category": "wellness",
            "color": "#8B5CF6"
        })
        assert response.status_code == 201
        assert response.json()["title"] == "Sleep hours"

    async def test_list_metrics(self, client):
        await client.post("/api/metrics", json={"title": "Sleep"})
        await client.post("/api/metrics", json={"title": "Mood"})
        response = await client.get("/api/metrics")
        assert len(response.json()) == 2

    async def test_get_metric(self, client):
        create = await client.post("/api/metrics", json={"title": "Sleep"})
        metric_id = create.json()["id"]
        response = await client.get(f"/api/metrics/{metric_id}")
        assert response.status_code == 200

    async def test_get_metric_not_found(self, client):
        response = await client.get("/api/metrics/999")
        assert response.status_code == 404

    async def test_update_metric(self, client):
        create = await client.post("/api/metrics", json={"title": "Sleep"})
        metric_id = create.json()["id"]
        response = await client.patch(f"/api/metrics/{metric_id}", json={"title": "Sleep Hours"})
        assert response.json()["title"] == "Sleep Hours"

    async def test_delete_metric(self, client):
        create = await client.post("/api/metrics", json={"title": "Sleep"})
        metric_id = create.json()["id"]
        response = await client.delete(f"/api/metrics/{metric_id}")
        assert response.status_code == 204

    async def test_log_metric(self, client):
        create = await client.post("/api/metrics", json={"title": "Sleep"})
        metric_id = create.json()["id"]
        response = await client.post(f"/api/metrics/{metric_id}/log", json={
            "value": 7.5,
            "date": "2026-04-15"
        })
        assert response.status_code == 201
        assert response.json()["value"] == 7.5

    async def test_get_metric_logs(self, client):
        create = await client.post("/api/metrics", json={"title": "Sleep"})
        metric_id = create.json()["id"]
        await client.post(f"/api/metrics/{metric_id}/log", json={"value": 7, "date": "2026-04-14"})
        await client.post(f"/api/metrics/{metric_id}/log", json={"value": 8, "date": "2026-04-15"})
        response = await client.get(f"/api/metrics/{metric_id}/logs")
        assert len(response.json()) == 2
```

**Step 4: Implement service + router** (mirror habit_service pattern)

**Step 5: Register router, run all tests, commit**

```bash
cd backend && pytest tests/ -v
git add backend/
git commit -m "feat: add Custom Metrics CRUD + logging API with validation and tests"
```

---

## Task 6: Analytics API (TDD)

**Files:**
- Create: `backend/app/services/analytics_service.py`
- Create: `backend/app/api/analytics.py`
- Modify: `backend/app/main.py` (register router)
- Create: `backend/tests/test_api/test_analytics.py`

**Step 1: Write failing tests**

```python
# backend/tests/test_api/test_analytics.py
import pytest

@pytest.mark.asyncio
class TestAnalyticsAPI:
    async def _seed_habit_with_logs(self, client, title="Water", days=7, skip_days=None):
        """Helper: create habit and log values for consecutive days."""
        skip_days = skip_days or []
        create = await client.post("/api/habits", json={
            "title": title, "frequency": "daily", "target_value": 8
        })
        habit_id = create.json()["id"]
        for i in range(days):
            if i not in skip_days:
                await client.post(f"/api/habits/{habit_id}/log", json={
                    "value": 8,
                    "date": f"2026-04-{15 - i:02d}"
                })
        return habit_id

    async def test_streaks(self, client):
        await self._seed_habit_with_logs(client, "Water", days=5)
        response = await client.get("/api/analytics/streaks")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["habit_title"] == "Water"
        assert data[0]["current_streak"] >= 1

    async def test_streaks_with_gap(self, client):
        await self._seed_habit_with_logs(client, "Water", days=5, skip_days=[1])
        response = await client.get("/api/analytics/streaks")
        data = response.json()
        # Streak should be 1 (only today, since yesterday was skipped)
        assert data[0]["current_streak"] == 1

    async def test_completion_rates(self, client):
        habit_id = await self._seed_habit_with_logs(client, "Water", days=7)
        response = await client.get("/api/analytics/completion?days=7")
        assert response.status_code == 200
        data = response.json()
        assert "overall_rate" in data
        assert data["overall_rate"] == 100.0

    async def test_trends(self, client):
        create = await client.post("/api/habits", json={"title": "Read"})
        habit_id = create.json()["id"]
        for i in range(7):
            await client.post(f"/api/habits/{habit_id}/log", json={
                "value": i + 1,
                "date": f"2026-04-{9 + i:02d}"
            })
        response = await client.get(f"/api/analytics/trends?days=7")
        assert response.status_code == 200
        data = response.json()
        assert len(data) > 0
```

**Step 2: Implement analytics service**

```python
# backend/app/services/analytics_service.py
from datetime import date, timedelta
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.habit import Habit, HabitLog

async def get_streaks(db: AsyncSession) -> list[dict]:
    habits = (await db.execute(select(Habit))).scalars().all()
    results = []
    for habit in habits:
        logs_result = await db.execute(
            select(HabitLog.date)
            .where(HabitLog.habit_id == habit.id)
            .order_by(HabitLog.date.desc())
        )
        dates = [row[0] for row in logs_result.all()]
        streak = 0
        check_date = date.today()
        for d in dates:
            if d == check_date:
                streak += 1
                check_date -= timedelta(days=1)
            elif d < check_date:
                break
        results.append({
            "habit_id": habit.id,
            "habit_title": habit.title,
            "current_streak": streak,
        })
    return results

async def get_completion_rates(db: AsyncSession, days: int = 7) -> dict:
    start_date = date.today() - timedelta(days=days - 1)
    habits = (await db.execute(select(Habit))).scalars().all()
    if not habits:
        return {"overall_rate": 0.0, "habits": []}

    habit_rates = []
    for habit in habits:
        log_count = (await db.execute(
            select(func.count(HabitLog.id))
            .where(HabitLog.habit_id == habit.id)
            .where(HabitLog.date >= start_date)
        )).scalar() or 0
        rate = min((log_count / days) * 100, 100.0)
        habit_rates.append({
            "habit_id": habit.id,
            "habit_title": habit.title,
            "completion_rate": round(rate, 1),
            "days_completed": log_count,
            "days_total": days,
        })

    overall = sum(h["completion_rate"] for h in habit_rates) / len(habit_rates) if habit_rates else 0
    return {"overall_rate": round(overall, 1), "habits": habit_rates}

async def get_trends(db: AsyncSession, days: int = 7) -> list[dict]:
    start_date = date.today() - timedelta(days=days - 1)
    result = await db.execute(
        select(HabitLog.date, func.count(HabitLog.id), func.avg(HabitLog.value))
        .where(HabitLog.date >= start_date)
        .group_by(HabitLog.date)
        .order_by(HabitLog.date)
    )
    return [
        {"date": str(row[0]), "total_logs": row[1], "avg_value": round(float(row[2]), 2)}
        for row in result.all()
    ]
```

**Step 3: Create analytics router**

```python
# backend/app/api/analytics.py
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services import analytics_service

router = APIRouter(prefix="/api/analytics", tags=["analytics"])

@router.get("/streaks")
async def get_streaks(db: AsyncSession = Depends(get_db)):
    return await analytics_service.get_streaks(db)

@router.get("/completion")
async def get_completion(days: int = Query(default=7, ge=1, le=365), db: AsyncSession = Depends(get_db)):
    return await analytics_service.get_completion_rates(db, days)

@router.get("/trends")
async def get_trends(days: int = Query(default=7, ge=1, le=365), db: AsyncSession = Depends(get_db)):
    return await analytics_service.get_trends(db, days)
```

**Step 4: Register router, run tests, commit**

```bash
cd backend && pytest tests/ -v
git add backend/
git commit -m "feat: add Analytics API — streaks, completion rates, trends"
```

---

## Task 7: Dashboard Layout API (TDD)

**Files:**
- Create: `backend/app/models/dashboard.py`
- Modify: `backend/app/models/__init__.py`
- Create: `backend/app/schemas/dashboard.py`
- Create: `backend/app/services/dashboard_service.py`
- Create: `backend/app/api/dashboard.py`
- Modify: `backend/app/main.py`
- Create: `backend/tests/test_api/test_dashboard.py`

**Step 1: Write failing tests**

```python
# backend/tests/test_api/test_dashboard.py
import pytest

DEFAULT_LAYOUT = [
    {"i": "tasks", "x": 0, "y": 0, "w": 8, "h": 4},
    {"i": "streaks", "x": 8, "y": 0, "w": 4, "h": 4},
    {"i": "habits", "x": 0, "y": 4, "w": 6, "h": 4},
    {"i": "weekly-progress", "x": 6, "y": 4, "w": 6, "h": 4},
    {"i": "metrics", "x": 0, "y": 8, "w": 4, "h": 3},
    {"i": "completion-trend", "x": 4, "y": 8, "w": 4, "h": 3},
    {"i": "quick-add", "x": 8, "y": 8, "w": 4, "h": 3},
]

@pytest.mark.asyncio
class TestDashboardAPI:
    async def test_get_default_layout(self, client):
        response = await client.get("/api/dashboard/layout")
        assert response.status_code == 200
        data = response.json()
        assert "widgets" in data
        assert len(data["widgets"]) == 7

    async def test_save_layout(self, client):
        new_layout = [{"i": "tasks", "x": 0, "y": 0, "w": 12, "h": 6}]
        response = await client.put("/api/dashboard/layout", json={"widgets": new_layout})
        assert response.status_code == 200
        # Verify it was saved
        get_resp = await client.get("/api/dashboard/layout")
        assert len(get_resp.json()["widgets"]) == 1
        assert get_resp.json()["widgets"][0]["w"] == 12
```

**Step 2: Implement model, schema, service, router**

```python
# backend/app/models/dashboard.py
from datetime import datetime
from sqlalchemy import JSON, DateTime
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base

DEFAULT_WIDGETS = [
    {"i": "tasks", "x": 0, "y": 0, "w": 8, "h": 4},
    {"i": "streaks", "x": 8, "y": 0, "w": 4, "h": 4},
    {"i": "habits", "x": 0, "y": 4, "w": 6, "h": 4},
    {"i": "weekly-progress", "x": 6, "y": 4, "w": 6, "h": 4},
    {"i": "metrics", "x": 0, "y": 8, "w": 4, "h": 3},
    {"i": "completion-trend", "x": 4, "y": 8, "w": 4, "h": 3},
    {"i": "quick-add", "x": 8, "y": 8, "w": 4, "h": 3},
]

class DashboardLayout(Base):
    __tablename__ = "dashboard_layouts"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    widgets: Mapped[list] = mapped_column(JSON, default=lambda: DEFAULT_WIDGETS)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
```

```python
# backend/app/schemas/dashboard.py
from pydantic import BaseModel

class WidgetPosition(BaseModel):
    i: str
    x: int
    y: int
    w: int
    h: int

class DashboardLayoutSchema(BaseModel):
    widgets: list[WidgetPosition]
```

**Step 3: Run tests, commit**

```bash
cd backend && pytest tests/ -v
git add backend/
git commit -m "feat: add Dashboard layout API with default widget config"
```

---

## Task 8: Seed Data & Postman Collection

**Files:**
- Create: `backend/app/seed/__init__.py`
- Create: `backend/app/seed/seed_data.py`
- Create: `backend/app/seed/__main__.py`
- Create: `postman/pulse-api.postman_collection.json`
- Create: `postman/pulse-local.postman_environment.json`

**Step 1: Create seed data script**

```python
# backend/app/seed/seed_data.py
from datetime import date, timedelta, datetime
import random

TASKS = [
    {"title": "Finish CS101 assignment", "description": "Chapter 5 exercises", "status": "in_progress", "priority": "high", "due_date": str(date.today() + timedelta(days=2)), "tags": ["school", "cs101"]},
    {"title": "Buy groceries", "description": "Milk, eggs, bread, vegetables", "status": "pending", "priority": "medium", "tags": ["personal", "errands"]},
    {"title": "Read chapter 8 of Biology", "status": "pending", "priority": "low", "due_date": str(date.today() + timedelta(days=5)), "tags": ["school", "biology"]},
    {"title": "Submit scholarship application", "status": "completed", "priority": "urgent", "due_date": str(date.today() - timedelta(days=1)), "tags": ["school", "important"]},
    {"title": "Plan weekend study group", "description": "Coordinate with Alex and Sam", "status": "pending", "priority": "medium", "tags": ["social", "school"]},
]

HABITS = [
    {"title": "Drink water", "frequency": "daily", "target_value": 8, "unit": "glasses", "color": "#3B82F6"},
    {"title": "Exercise", "frequency": "daily", "target_value": 30, "unit": "minutes", "color": "#EF4444"},
    {"title": "Read", "frequency": "daily", "target_value": 20, "unit": "pages", "color": "#8B5CF6"},
    {"title": "Meditate", "frequency": "daily", "target_value": 10, "unit": "minutes", "color": "#10B981"},
]

METRICS = [
    {"title": "Sleep", "unit": "hours", "category": "wellness", "color": "#6366F1"},
    {"title": "Mood", "unit": "score (1-10)", "category": "wellness", "color": "#F59E0B"},
    {"title": "Daily spending", "unit": "USD", "category": "finance", "color": "#EC4899"},
]

def generate_habit_logs(habit_index: int, days: int = 14):
    """Generate realistic habit logs with some gaps."""
    logs = []
    today = date.today()
    for i in range(days):
        # Skip some days randomly (20% chance) to make it realistic
        if random.random() < 0.2:
            continue
        d = today - timedelta(days=i)
        targets = [8, 30, 20, 10]  # matches HABITS target_values
        target = targets[habit_index]
        value = round(random.uniform(target * 0.5, target * 1.2), 1)
        logs.append({"value": value, "date": str(d)})
    return logs

def generate_metric_logs(metric_index: int, days: int = 14):
    """Generate realistic metric logs."""
    logs = []
    today = date.today()
    ranges = [(5.5, 9.5), (3, 10), (0, 50)]  # sleep hours, mood, spending
    low, high = ranges[metric_index]
    for i in range(days):
        if random.random() < 0.1:  # 10% chance to skip
            continue
        d = today - timedelta(days=i)
        value = round(random.uniform(low, high), 1)
        logs.append({"value": value, "date": str(d)})
    return logs
```

**Step 2: Create seed runner**

```python
# backend/app/seed/__main__.py
"""Run with: python -m app.seed"""
import asyncio
import httpx

BASE_URL = "http://localhost:8000"

async def seed():
    from app.seed.seed_data import TASKS, HABITS, METRICS, generate_habit_logs, generate_metric_logs

    async with httpx.AsyncClient(base_url=BASE_URL) as client:
        print("Seeding tasks...")
        for task in TASKS:
            r = await client.post("/api/tasks", json=task)
            print(f"  Created: {task['title']} ({r.status_code})")

        print("\nSeeding habits...")
        for i, habit in enumerate(HABITS):
            r = await client.post("/api/habits", json=habit)
            habit_id = r.json()["id"]
            print(f"  Created: {habit['title']} (id={habit_id})")
            logs = generate_habit_logs(i)
            for log in logs:
                await client.post(f"/api/habits/{habit_id}/log", json=log)
            print(f"    Logged {len(logs)} entries")

        print("\nSeeding metrics...")
        for i, metric in enumerate(METRICS):
            r = await client.post("/api/metrics", json=metric)
            metric_id = r.json()["id"]
            print(f"  Created: {metric['title']} (id={metric_id})")
            logs = generate_metric_logs(i)
            for log in logs:
                await client.post(f"/api/metrics/{metric_id}/log", json=log)
            print(f"    Logged {len(logs)} entries")

        print("\nSeed complete!")

if __name__ == "__main__":
    asyncio.run(seed())
```

**Step 3: Create Postman collection**

Create `postman/pulse-api.postman_collection.json` with all endpoints, example request bodies, and test scripts. Include:
- Health check
- Tasks: create, list, list with filters, get by id, update, delete
- Habits: create, list, get, update, delete, log, get logs
- Metrics: create, list, get, update, delete, log, get logs
- Analytics: streaks, completion, trends
- Dashboard: get layout, save layout

Each request should include:
- Example request body with realistic data
- Test script: `pm.test("Status code is 2xx", () => pm.response.to.have.status(expectedCode))`
- Test script: `pm.test("Response has correct shape", () => { /* validate keys */ })`

Create `postman/pulse-local.postman_environment.json`:
```json
{
  "name": "Pulse Local",
  "values": [
    {"key": "baseUrl", "value": "http://localhost:8000", "enabled": true},
    {"key": "taskId", "value": "1", "enabled": true},
    {"key": "habitId", "value": "1", "enabled": true},
    {"key": "metricId", "value": "1", "enabled": true}
  ]
}
```

**Step 4: Run seed against running server to verify**

```bash
cd backend && uvicorn app.main:app --reload &
sleep 2
python -m app.seed
```

**Step 5: Commit**

```bash
git add backend/app/seed/ postman/
git commit -m "feat: add seed data script and Postman collection for API testing"
```

---

## Task 9: Alembic Migrations Setup

**Files:**
- Create: `backend/alembic.ini`
- Create: `backend/alembic/env.py`
- Create: `backend/alembic/versions/` (auto-generated)

**Step 1: Initialize Alembic**

```bash
cd backend && alembic init alembic
```

**Step 2: Configure alembic/env.py**

Update `target_metadata` to use `Base.metadata` and import all models:

```python
from app.core.database import Base
from app.models import Task, Habit, HabitLog  # noqa: ensure models are loaded
from app.models.metric import CustomMetric, MetricLog
from app.models.dashboard import DashboardLayout
target_metadata = Base.metadata
```

Set `sqlalchemy.url` in alembic.ini to `sqlite:///./pulse.db`

**Step 3: Generate initial migration**

```bash
cd backend && alembic revision --autogenerate -m "initial schema"
```

**Step 4: Apply migration**

```bash
cd backend && alembic upgrade head
```

**Step 5: Commit**

```bash
git add backend/alembic* backend/alembic.ini
git commit -m "feat: add Alembic migrations for all models"
```

---

## Task 10: Frontend Project Scaffolding

**Files:**
- Create: `frontend/` (via Vite)
- Modify: `frontend/package.json` (add dependencies)
- Create: `frontend/tailwind.config.js`
- Create: `frontend/src/index.css` (Tailwind directives + theme)
- Modify: `frontend/src/App.tsx`

**Step 1: Scaffold with Vite**

```bash
npm create vite@latest frontend -- --template react-ts
cd frontend && npm install
```

**Step 2: Install dependencies**

```bash
cd frontend && npm install react-grid-layout recharts framer-motion zustand dexie dexie-react-hooks tailwindcss @tailwindcss/vite
npm install -D @types/react-grid-layout vitest @testing-library/react @testing-library/jest-dom jsdom
```

**Step 3: Configure Tailwind**

Set up `tailwind.config.js` with custom theme colors:

```js
// frontend/tailwind.config.js
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        pulse: {
          purple: "#8B5CF6",
          teal: "#14B8A6",
          orange: "#F97316",
          blue: "#3B82F6",
          pink: "#EC4899",
          green: "#10B981",
        },
      },
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', "Inter", "system-ui", "sans-serif"],
      },
      borderRadius: {
        xl: "12px",
        "2xl": "16px",
      },
    },
  },
  plugins: [],
};
```

**Step 4: Set up base styles in index.css**

```css
@import "tailwindcss";

@theme {
  --color-pulse-purple: #8B5CF6;
  --color-pulse-teal: #14B8A6;
  --color-pulse-orange: #F97316;
  --color-pulse-blue: #3B82F6;
  --color-pulse-pink: #EC4899;
  --color-pulse-green: #10B981;
  --font-sans: "Plus Jakarta Sans", "Inter", system-ui, sans-serif;
}

body {
  @apply bg-gray-50 text-gray-900 font-sans antialiased;
}
```

**Step 5: Create minimal App.tsx that renders**

```tsx
// frontend/src/App.tsx
function App() {
  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <h1 className="text-3xl font-bold text-pulse-purple">Pulse</h1>
      <p className="text-gray-500 mt-2">Your life dashboard</p>
    </div>
  );
}
export default App;
```

**Step 6: Verify it builds and runs**

```bash
cd frontend && npm run dev -- --open
```

**Step 7: Commit**

```bash
git add frontend/
git commit -m "feat: scaffold frontend with Vite, React, TypeScript, Tailwind"
```

---

## Task 11: Frontend TypeScript Types & API Client

**Files:**
- Create: `frontend/src/types/index.ts`
- Create: `frontend/src/services/api.ts`

**Step 1: Define TypeScript types** (mirror backend Pydantic schemas)

```typescript
// frontend/src/types/index.ts
export type TaskStatus = "pending" | "in_progress" | "completed";
export type TaskPriority = "low" | "medium" | "high" | "urgent";
export type HabitFrequency = "daily" | "weekly" | "custom";

export interface Task {
  id: number;
  title: string;
  description: string | null;
  status: TaskStatus;
  priority: TaskPriority;
  due_date: string | null;
  tags: string[];
  created_at: string;
  updated_at: string;
}

export interface TaskCreate {
  title: string;
  description?: string;
  status?: TaskStatus;
  priority?: TaskPriority;
  due_date?: string;
  tags?: string[];
}

export interface Habit {
  id: number;
  title: string;
  description: string | null;
  frequency: HabitFrequency;
  target_value: number;
  unit: string | null;
  color: string | null;
  created_at: string;
}

export interface HabitLog {
  id: number;
  habit_id: number;
  date: string;
  value: number;
  notes: string | null;
  created_at: string;
}

export interface CustomMetric {
  id: number;
  title: string;
  description: string | null;
  unit: string | null;
  category: string | null;
  color: string | null;
  created_at: string;
}

export interface MetricLog {
  id: number;
  metric_id: number;
  date: string;
  value: number;
  notes: string | null;
  created_at: string;
}

export interface WidgetPosition {
  i: string;
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface StreakData {
  habit_id: number;
  habit_title: string;
  current_streak: number;
}

export interface CompletionData {
  overall_rate: number;
  habits: {
    habit_id: number;
    habit_title: string;
    completion_rate: number;
    days_completed: number;
    days_total: number;
  }[];
}
```

**Step 2: Create API client**

```typescript
// frontend/src/services/api.ts
const BASE_URL = "http://localhost:8000/api";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    throw new Error(`API error: ${res.status}`);
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

export const api = {
  tasks: {
    list: (params?: Record<string, string>) => {
      const qs = params ? "?" + new URLSearchParams(params) : "";
      return request<Task[]>(`/tasks${qs}`);
    },
    get: (id: number) => request<Task>(`/tasks/${id}`),
    create: (data: TaskCreate) => request<Task>("/tasks", { method: "POST", body: JSON.stringify(data) }),
    update: (id: number, data: Partial<TaskCreate>) => request<Task>(`/tasks/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
    delete: (id: number) => request<void>(`/tasks/${id}`, { method: "DELETE" }),
  },
  // habits, metrics, analytics, dashboard follow same pattern
};
```

(Complete the api object with habits, metrics, analytics, dashboard methods following the same pattern.)

**Step 3: Commit**

```bash
git add frontend/src/types/ frontend/src/services/
git commit -m "feat: add TypeScript types and API client for all endpoints"
```

---

## Task 12: Zustand Stores

**Files:**
- Create: `frontend/src/stores/taskStore.ts`
- Create: `frontend/src/stores/habitStore.ts`
- Create: `frontend/src/stores/metricStore.ts`
- Create: `frontend/src/stores/dashboardStore.ts`
- Create: `frontend/src/stores/voiceStore.ts`

**Step 1: Create task store**

```typescript
// frontend/src/stores/taskStore.ts
import { create } from "zustand";
import { api } from "../services/api";
import type { Task, TaskCreate, TaskStatus, TaskPriority } from "../types";

interface TaskStore {
  tasks: Task[];
  loading: boolean;
  filterStatus: TaskStatus | null;
  filterPriority: TaskPriority | null;
  fetchTasks: () => Promise<void>;
  addTask: (data: TaskCreate) => Promise<void>;
  updateTask: (id: number, data: Partial<TaskCreate>) => Promise<void>;
  deleteTask: (id: number) => Promise<void>;
  setFilterStatus: (status: TaskStatus | null) => void;
  setFilterPriority: (priority: TaskPriority | null) => void;
}

export const useTaskStore = create<TaskStore>((set, get) => ({
  tasks: [],
  loading: false,
  filterStatus: null,
  filterPriority: null,
  fetchTasks: async () => {
    set({ loading: true });
    const params: Record<string, string> = {};
    const { filterStatus, filterPriority } = get();
    if (filterStatus) params.status = filterStatus;
    if (filterPriority) params.priority = filterPriority;
    const tasks = await api.tasks.list(params);
    set({ tasks, loading: false });
  },
  addTask: async (data) => {
    await api.tasks.create(data);
    await get().fetchTasks();
  },
  updateTask: async (id, data) => {
    await api.tasks.update(id, data);
    await get().fetchTasks();
  },
  deleteTask: async (id) => {
    await api.tasks.delete(id);
    await get().fetchTasks();
  },
  setFilterStatus: (status) => set({ filterStatus: status }),
  setFilterPriority: (priority) => set({ filterPriority: priority }),
}));
```

**Step 2: Create remaining stores** (habitStore, metricStore, dashboardStore, voiceStore) following same pattern.

**Step 3: Commit**

```bash
git add frontend/src/stores/
git commit -m "feat: add Zustand stores for tasks, habits, metrics, dashboard, voice"
```

---

## Task 13: UI Design System Components

**Files:**
- Create: `frontend/src/components/ui/Card.tsx`
- Create: `frontend/src/components/ui/Button.tsx`
- Create: `frontend/src/components/ui/Badge.tsx`
- Create: `frontend/src/components/ui/ProgressRing.tsx`
- Create: `frontend/src/components/ui/Toast.tsx`

**Step 1: Build base UI components**

Card with shadow, rounded corners, light theme:
```tsx
// frontend/src/components/ui/Card.tsx
import { motion } from "framer-motion";

interface CardProps {
  children: React.ReactNode;
  className?: string;
}

export function Card({ children, className = "" }: CardProps) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      className={`bg-white rounded-2xl shadow-sm border border-gray-100 p-5 ${className}`}
    >
      {children}
    </motion.div>
  );
}
```

Build Button, Badge (priority colors), ProgressRing (SVG circle for habit completion), Toast (confirmation with undo).

**Step 2: Commit**

```bash
git add frontend/src/components/ui/
git commit -m "feat: add shared UI design system — Card, Button, Badge, ProgressRing, Toast"
```

---

## Task 14: Task List Widget

**Files:**
- Create: `frontend/src/components/widgets/TaskListWidget.tsx`
- Create: `frontend/src/components/widgets/TaskItem.tsx`
- Create: `frontend/tests/components/TaskListWidget.test.tsx`

**Step 1: Write failing component test**

```tsx
// frontend/tests/components/TaskListWidget.test.tsx
import { render, screen } from "@testing-library/react";
import { describe, it, expect } from "vitest";
import { TaskItem } from "../../src/components/widgets/TaskItem";

describe("TaskItem", () => {
  it("renders task title", () => {
    render(<TaskItem task={{ id: 1, title: "Buy groceries", status: "pending", priority: "medium", description: null, due_date: null, tags: [], created_at: "", updated_at: "" }} />);
    expect(screen.getByText("Buy groceries")).toBeInTheDocument();
  });

  it("shows priority badge", () => {
    render(<TaskItem task={{ id: 1, title: "Test", status: "pending", priority: "high", description: null, due_date: null, tags: [], created_at: "", updated_at: "" }} />);
    expect(screen.getByText("high")).toBeInTheDocument();
  });
});
```

**Step 2: Run to verify fail, implement components, run to verify pass**

**Step 3: Commit**

```bash
git add frontend/src/components/widgets/Task* frontend/tests/
git commit -m "feat: add TaskList widget with priority badges and completion toggle"
```

---

## Task 15: Habit Tracker Widget

**Files:**
- Create: `frontend/src/components/widgets/HabitTrackerWidget.tsx`
- Create: `frontend/tests/components/HabitTrackerWidget.test.tsx`

Build daily habit checklist with toggle buttons and progress rings. Each habit shows: title, progress ring (logged/target), toggle button to log today.

**Commit:**
```bash
git commit -m "feat: add HabitTracker widget with progress rings and daily logging"
```

---

## Task 16: Streak Counter Widget

**Files:**
- Create: `frontend/src/components/widgets/StreakWidget.tsx`

Animated streak counter — shows current streak per habit with flame icon. Uses Framer Motion for the flame flicker animation and number count-up.

**Commit:**
```bash
git commit -m "feat: add Streak widget with animated counter and flame icon"
```

---

## Task 17: Chart Widgets (Weekly Progress + Completion Trend)

**Files:**
- Create: `frontend/src/components/widgets/WeeklyProgressWidget.tsx`
- Create: `frontend/src/components/widgets/CompletionTrendWidget.tsx`
- Create: `frontend/src/components/widgets/MetricWidget.tsx`

Use Recharts:
- **WeeklyProgress**: `BarChart` — bars per day, color-coded by habit
- **CompletionTrend**: `AreaChart` — 30-day rolling completion rate, gradient fill
- **MetricWidget**: `LineChart` sparkline + large current value display

**Commit:**
```bash
git commit -m "feat: add chart widgets — WeeklyProgress, CompletionTrend, MetricWidget"
```

---

## Task 18: Quick Add Widget (Text + Voice)

**Files:**
- Create: `frontend/src/components/widgets/QuickAddWidget.tsx`
- Create: `frontend/src/components/voice/VoiceButton.tsx`
- Create: `frontend/src/hooks/useVoiceInput.ts`

**Step 1: Create voice input hook**

```typescript
// frontend/src/hooks/useVoiceInput.ts
import { useState, useCallback, useRef } from "react";

export function useVoiceInput() {
  const [isListening, setIsListening] = useState(false);
  const [transcript, setTranscript] = useState("");
  const recognitionRef = useRef<SpeechRecognition | null>(null);

  const startListening = useCallback(() => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) return;

    const recognition = new SpeechRecognition();
    recognition.continuous = false;
    recognition.interimResults = false;
    recognition.lang = "en-US";

    recognition.onresult = (event) => {
      const text = event.results[0][0].transcript;
      setTranscript(text);
      setIsListening(false);
    };

    recognition.onerror = () => setIsListening(false);
    recognition.onend = () => setIsListening(false);

    recognitionRef.current = recognition;
    recognition.start();
    setIsListening(true);
  }, []);

  const stopListening = useCallback(() => {
    recognitionRef.current?.stop();
    setIsListening(false);
  }, []);

  return { isListening, transcript, startListening, stopListening, setTranscript };
}
```

**Step 2: Build QuickAddWidget** — text input + mic button, parses basic intents ("add [task]", "log [habit] [value]")

**Step 3: Commit**

```bash
git commit -m "feat: add QuickAdd widget with voice input via Web Speech API"
```

---

## Task 19: Dashboard Layout with react-grid-layout

**Files:**
- Create: `frontend/src/components/dashboard/Dashboard.tsx`
- Create: `frontend/src/components/dashboard/WidgetContainer.tsx`
- Modify: `frontend/src/App.tsx`

**Step 1: Create Dashboard**

```tsx
// frontend/src/components/dashboard/Dashboard.tsx
import { Responsive, WidthProvider } from "react-grid-layout";
import "react-grid-layout/css/styles.css";
import "react-resizable/css/styles.css";
import { useDashboardStore } from "../../stores/dashboardStore";
import { WidgetContainer } from "./WidgetContainer";

const ResponsiveGridLayout = WidthProvider(Responsive);

export function Dashboard() {
  const { layout, updateLayout } = useDashboardStore();

  return (
    <div className="min-h-screen bg-gray-50 p-6">
      <header className="mb-8">
        <h1 className="text-3xl font-bold text-pulse-purple">Pulse</h1>
        <p className="text-gray-500">Your life dashboard</p>
      </header>
      <ResponsiveGridLayout
        className="layout"
        layouts={{ lg: layout }}
        breakpoints={{ lg: 1200, md: 996, sm: 768 }}
        cols={{ lg: 12, md: 8, sm: 4 }}
        rowHeight={80}
        onLayoutChange={(newLayout) => updateLayout(newLayout)}
        draggableHandle=".widget-drag-handle"
        isResizable
        isDraggable
      >
        {layout.map((widget) => (
          <div key={widget.i}>
            <WidgetContainer widgetId={widget.i} />
          </div>
        ))}
      </ResponsiveGridLayout>
    </div>
  );
}
```

**Step 2: Create WidgetContainer** that maps widget IDs to components

**Step 3: Update App.tsx to render Dashboard**

**Step 4: Commit**

```bash
git commit -m "feat: add drag-and-drop Dashboard layout with react-grid-layout"
```

---

## Task 20: IndexedDB Local Storage Layer

**Files:**
- Create: `frontend/src/services/db.ts`

**Step 1: Set up Dexie database**

```typescript
// frontend/src/services/db.ts
import Dexie, { type Table } from "dexie";
import type { Task, Habit, HabitLog, CustomMetric, MetricLog, WidgetPosition } from "../types";

class PulseDB extends Dexie {
  tasks!: Table<Task, number>;
  habits!: Table<Habit, number>;
  habitLogs!: Table<HabitLog, number>;
  metrics!: Table<CustomMetric, number>;
  metricLogs!: Table<MetricLog, number>;
  dashboardLayout!: Table<{ id: number; widgets: WidgetPosition[] }, number>;

  constructor() {
    super("PulseDB");
    this.version(1).stores({
      tasks: "++id, status, priority, due_date",
      habits: "++id",
      habitLogs: "++id, habit_id, date",
      metrics: "++id",
      metricLogs: "++id, metric_id, date",
      dashboardLayout: "id",
    });
  }
}

export const db = new PulseDB();
```

**Step 2: Update stores to write to IndexedDB first, then sync to API**

**Step 3: Commit**

```bash
git commit -m "feat: add IndexedDB local storage layer with Dexie.js"
```

---

## Task 21: Frontend Testing Setup & Core Tests

**Files:**
- Modify: `frontend/vite.config.ts` (add test config)
- Create: `frontend/tests/setup.ts`
- Create: `frontend/tests/stores/taskStore.test.ts`

**Step 1: Configure Vitest**

Add to `frontend/vite.config.ts`:
```typescript
/// <reference types="vitest" />
export default defineConfig({
  // ... existing config
  test: {
    globals: true,
    environment: "jsdom",
    setupFiles: "./tests/setup.ts",
  },
});
```

**Step 2: Write store tests and component tests**

**Step 3: Run tests**

```bash
cd frontend && npx vitest run
```

**Step 4: Commit**

```bash
git commit -m "feat: add Vitest config and frontend tests for stores and components"
```

---

## Task 22: Polish & Integration

**Files:**
- Modify: various frontend components

**Step 1: Add micro-animations**
- Confetti burst on task completion (Framer Motion)
- Streak flame flicker animation
- Smooth widget entrance animations
- Hover effects on cards

**Step 2: Responsive layout adjustments**
- Ensure dashboard works at tablet breakpoints
- Widget min sizes for readability

**Step 3: Add Google Fonts (Plus Jakarta Sans) to index.html**

**Step 4: Run full test suite**

```bash
cd backend && pytest tests/ -v
cd frontend && npx vitest run
```

**Step 5: Commit**

```bash
git commit -m "feat: add micro-animations, polish UI, responsive adjustments"
```

---

## Task 23: E2E Tests with Playwright

**Files:**
- Create: `frontend/e2e/dashboard.spec.ts`
- Create: `frontend/playwright.config.ts`

**Step 1: Install Playwright**

```bash
cd frontend && npm install -D @playwright/test && npx playwright install
```

**Step 2: Write E2E tests for critical flows**

- Add a task via Quick Add
- Complete a task (checkbox)
- Log a habit
- Verify chart renders with data
- Drag-and-drop widget reorder
- Voice input (mock SpeechRecognition)

**Step 3: Run E2E tests**

```bash
cd frontend && npx playwright test
```

**Step 4: Commit**

```bash
git commit -m "feat: add Playwright E2E tests for critical dashboard flows"
```

---

## Task 24: Final Cleanup & Push

**Step 1: Create .gitignore**

```
# Python
__pycache__/
*.pyc
*.db
.env
backend/venv/

# Node
node_modules/
dist/
.vite/

# IDE
.vscode/
.idea/

# OS
.DS_Store
```

**Step 2: Run full test suite one final time**

```bash
cd backend && pytest tests/ -v --tb=short
cd frontend && npx vitest run
cd frontend && npx playwright test
```

**Step 3: Commit and push**

```bash
git add .
git commit -m "chore: add .gitignore and final cleanup"
git push -u origin main
```

---

## Summary

| Task | Component | Estimated Steps |
|------|-----------|----------------|
| 1 | Backend scaffolding | 9 |
| 2 | Task model + schemas | 7 |
| 3 | Tasks API | 7 |
| 4 | Habits model + API | 12 |
| 5 | Metrics model + API | 5 |
| 6 | Analytics API | 4 |
| 7 | Dashboard layout API | 3 |
| 8 | Seed data + Postman | 5 |
| 9 | Alembic migrations | 5 |
| 10 | Frontend scaffolding | 7 |
| 11 | Types + API client | 3 |
| 12 | Zustand stores | 3 |
| 13 | UI design system | 2 |
| 14 | Task List widget | 3 |
| 15 | Habit Tracker widget | 2 |
| 16 | Streak widget | 2 |
| 17 | Chart widgets | 2 |
| 18 | Quick Add + Voice | 3 |
| 19 | Dashboard layout | 4 |
| 20 | IndexedDB layer | 3 |
| 21 | Frontend tests | 4 |
| 22 | Polish & integration | 5 |
| 23 | E2E Playwright tests | 4 |
| 24 | Final cleanup + push | 3 |

**Total: 24 tasks, ~107 steps**
