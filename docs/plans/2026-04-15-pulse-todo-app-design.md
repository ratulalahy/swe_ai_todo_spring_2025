# Pulse — Life Dashboard Todo App Design

**Date:** 2026-04-15
**Status:** Approved

---

## 1. Product Identity & Target Audience

**App Name:** Pulse

**Target Audience:** Students & young adults (18-25) building personal productivity systems for the first time. Design-conscious, mobile-aware, want something premium without a premium price.

**Core Value Proposition:** One dashboard to manage your entire life — tasks, habits, and personal metrics — with smart insights that help you understand your patterns.

**Market Gap:** Existing apps force users to choose: Todoist (tasks only), Habitica (gamified habits), or Notion (powerful but overwhelming). Pulse gives a curated, opinionated default that works immediately, with full customization for power users.

**Key Differentiators:**
- Widget-based customizable dashboard (not locked layouts)
- Rich analytics/charts as first-class citizens (not buried in settings)
- Voice input for quick task/habit entry
- AI-powered nudges (Milestone 2)
- Light gamification (streaks, progress rings) — premium, not childish
- Local-first with optional cloud sync

**Milestones:**
- **Milestone 1 (MVP):** Dashboard + Todos + Habits + Charts + Voice Input + Seed Data + Postman Collection
- **Milestone 2:** Cloud sync, user auth, AI nudges, more widget types
- **Milestone 3:** Timeline view, social/sharing features

---

## 2. Architecture & Tech Stack

### Frontend
- React 18 + TypeScript
- Vite (build tool)
- `react-grid-layout` — drag-and-drop widget system
- `Recharts` — charts/graphs
- `Framer Motion` — animations
- Tailwind CSS — utility-first styling, light theme
- Web Speech API — browser-native voice input
- IndexedDB via `Dexie.js` — local-first storage
- Zustand — state management

### Backend
- FastAPI (Python)
- SQLAlchemy + Alembic (ORM + migrations)
- SQLite (dev/local) + PostgreSQL (cloud sync)
- Pydantic v2 — request/response validation
- JWT auth (Milestone 2)
- WebSocket support (future real-time sync)

### Project Structure
```
swe_ai/
├── frontend/                # React + Vite
│   ├── src/
│   │   ├── components/
│   │   │   ├── dashboard/   # Grid layout, widget container
│   │   │   ├── widgets/     # Todo, Habits, Charts, Streaks
│   │   │   ├── voice/       # Voice input component
│   │   │   └── ui/          # Shared design system
│   │   ├── stores/          # Zustand state management
│   │   ├── hooks/           # Custom React hooks
│   │   ├── services/        # API client, IndexedDB layer
│   │   └── types/           # TypeScript types
├── backend/                 # FastAPI
│   ├── app/
│   │   ├── api/             # Route handlers
│   │   ├── models/          # SQLAlchemy models
│   │   ├── schemas/         # Pydantic schemas (validation)
│   │   ├── services/        # Business logic
│   │   ├── core/            # Config, auth, DB setup
│   │   └── seed/            # Seed data for development/testing
│   ├── tests/               # Pytest test suite
│   └── alembic/             # Migrations
├── postman/                 # Postman collection + environment
└── docs/plans/
```

---

## 3. Data Models

### User
- id, name, email, preferences (JSON), layout_config (JSON), created_at

### Task
- id, title, description, status (pending/in_progress/completed), priority (low/medium/high/urgent), due_date, tags (JSON array), created_at, updated_at

### Habit
- id, title, description, frequency (daily/weekly/custom), target_value, unit, color, created_at

### HabitLog
- id, habit_id (FK), date, value, notes, created_at

### CustomMetric
- id, title, description, unit, category (user-defined string), color, created_at

### MetricLog
- id, metric_id (FK), date, value, notes, created_at

---

## 4. API Design

### Endpoints

```
# Tasks
POST   /api/tasks              — create task
GET    /api/tasks               — list tasks (filter: status, priority, due_date, tags)
GET    /api/tasks/{id}          — get single task
PATCH  /api/tasks/{id}          — update task
DELETE /api/tasks/{id}          — delete task

# Habits
POST   /api/habits              — create habit
GET    /api/habits               — list habits
GET    /api/habits/{id}         — get single habit
PATCH  /api/habits/{id}         — update habit
DELETE /api/habits/{id}         — delete habit
POST   /api/habits/{id}/log     — log habit completion
GET    /api/habits/{id}/logs    — get habit logs (filter: date range)

# Custom Metrics
POST   /api/metrics              — create metric
GET    /api/metrics               — list metrics
GET    /api/metrics/{id}         — get single metric
PATCH  /api/metrics/{id}         — update metric
DELETE /api/metrics/{id}         — delete metric
POST   /api/metrics/{id}/log     — log metric value
GET    /api/metrics/{id}/logs    — get metric logs (filter: date range)

# Analytics
GET    /api/analytics/streaks         — current streaks per habit
GET    /api/analytics/completion      — completion rates (filter: period)
GET    /api/analytics/trends          — trend data for charts (filter: metric, period)

# Dashboard
GET    /api/dashboard/layout          — get user's widget layout
PUT    /api/dashboard/layout          — save widget layout

# Voice (future)
POST   /api/voice/parse               — parse voice transcript into action
```

### Pydantic Validation
- All request bodies validated via Pydantic v2 schemas
- Strict type checking, field constraints (min/max length, enums for status/priority/frequency)
- Custom validators for date ranges, tag formats
- Consistent error response format: `{ "detail": [ { "loc": [...], "msg": "...", "type": "..." } ] }`

---

## 5. Widget System & UI Design

### MVP Widget Set
| Widget | Purpose | Visual Style |
|---|---|---|
| Task List | Create, check off, prioritize tasks | Card list with priority colors |
| Habit Tracker | Daily habit checklist | Toggle buttons with progress ring |
| Streak Counter | Consecutive days of habit completion | Animated flame/counter |
| Weekly Progress | Bar/line chart of completions over 7 days | Recharts bar chart |
| Completion Trend | 30-day rolling completion rate | Recharts area chart |
| Custom Metric | Log any user-defined number | Sparkline + current value |
| Quick Add | Voice or text input to add tasks/habits | Mic button + text field |

### Default Dashboard Layout (new users)
- Top row: Today's Tasks (2/3 width) + Streak Counter (1/3)
- Middle row: Habits Checklist (1/2) + Weekly Progress Chart (1/2)
- Bottom row: Custom Metrics (1/3) + Completion Trend (1/3) + Quick Add (1/3)

### UI Design Principles
- Light theme with vibrant accent palette (purples, teals, warm oranges)
- Generous whitespace, rounded corners (12-16px), subtle shadows
- Micro-animations on interactions (check-off confetti, streak flame flicker)
- Typography: Inter or Plus Jakarta Sans
- Responsive: desktop-first, usable on tablet

### Voice Input Flow
1. User clicks mic button (or keyboard shortcut)
2. Web Speech API transcribes speech
3. Basic NLP parses intent: "Add buy groceries" → new task
4. Confirmation toast with undo option

---

## 6. Data Flow (Local-First)

```
User Action → Zustand Store → IndexedDB (instant) → UI updates
                                   ↓ (background, when online — Milestone 2)
                               FastAPI → PostgreSQL
                                   ↓
                               Sync confirmation back to client
```

- All writes hit IndexedDB first — UI is always instant
- Background sync queue pushes to FastAPI when online (Milestone 2)
- Conflict resolution: last-write-wins for MVP

### Zustand Stores
- `useTaskStore` — tasks CRUD + filters
- `useHabitStore` — habits + daily log state
- `useMetricStore` — custom metrics + logs
- `useDashboardStore` — layout config, widget states
- `useVoiceStore` — mic state, transcript, parsed action

---

## 7. Testing, Validation & API Testing

### Backend Testing (Pytest)
- Unit tests for all Pydantic schemas (validation edge cases)
- Unit tests for service layer business logic
- Integration tests for all API endpoints (httpx AsyncClient)
- Test fixtures with seed data
- Coverage target: 80%+

### Frontend Testing (Vitest + React Testing Library)
- Component tests for each widget
- Store tests for Zustand state logic
- Integration tests for voice input flow

### E2E Testing (Playwright)
- Critical flows: add task, complete task, log habit, view charts, voice input
- Dashboard drag-and-drop layout persistence

### Seed Data (for development & Postman testing)
Predefined dataset loaded via `python -m app.seed`:
- 5 sample tasks (various statuses, priorities, due dates)
- 4 sample habits (daily water, exercise, reading, meditation)
- 14 days of habit logs (realistic patterns with some gaps)
- 3 custom metrics (sleep hours, mood 1-10, spending)
- 14 days of metric logs
- Default dashboard layout

### Postman Collection
- `postman/pulse-api.postman_collection.json` — all endpoints with example requests/responses
- `postman/pulse-local.postman_environment.json` — local dev environment variables
- Pre-request scripts for dynamic data (timestamps, IDs)
- Test scripts validating response status and schema shape

---

## 8. Deployment (Later Milestones)

- Frontend: Vercel or Netlify (static SPA)
- Backend: Railway or Fly.io (FastAPI)
- DB: Supabase PostgreSQL (cloud sync)

---

## 9. MVP Scope Boundary

**IN for Milestone 1:**
- Modular dashboard with drag-and-drop widgets
- Task CRUD with priority, status, tags, due dates
- Habit tracking with daily logging
- Custom metrics with logging
- Charts: weekly progress, completion trends, sparklines
- Voice input for task/habit creation
- Streak tracking with light gamification
- Local-first storage (IndexedDB)
- FastAPI backend with full CRUD + analytics endpoints
- Pydantic validation on all endpoints
- Seed data for development
- Postman collection for API testing
- Pytest + Vitest test suites

**OUT for Milestone 1:**
- User auth / cloud sync (Milestone 2)
- AI nudges (Milestone 2)
- Timeline view (Milestone 3)
- Mobile app (web responsive only)
- Social/sharing features (Milestone 3)
