# EventPulse – Event Ticket Booking System

EventPulse is a full-stack Event Ticket Booking System built for the Incubyte **TDD Kata: Event Ticket Booking System** assessment. It provides a RESTful FastAPI backend backed by PostgreSQL and SQLAlchemy, paired with a responsive React and Tailwind CSS single-page application.

---

## Overview & Objectives

- **Test-Driven Development (TDD)**: Backend features were developed test-first (Red → Green → Refactor) with Pytest covering authentication, event management, search/filtering, ticket booking, cancellation, database constraints, and concurrency safety.
- **Transactional Integrity**: Prevents overselling under simultaneous booking requests via atomic SQLAlchemy conditional updates, preserves ticket prices at booking time, and restores seats at most once upon cancellation.
- **Role-Based Security**: Secures endpoints with Bearer JWT tokens, hashes passwords with **Argon2id** (with automatic transparent upgrade for legacy bcrypt accounts on login), and restricts event administration endpoints to `admin` users.
- **Interactive API Documentation**: Exposes live OpenAPI / Swagger UI at `/docs`.

---

## Technology Stack

| Layer | Technology |
| --- | --- |
| **Frontend** | React.js (`19.x`), JavaScript, HTML5, CSS3, Tailwind CSS (`@tailwindcss/vite`), React Router, Axios, Vite |
| **Backend** | Python (`3.13`), FastAPI, Uvicorn |
| **Database & ORM** | PostgreSQL (`16`), SQLAlchemy (`2.1`), `psycopg` (`v3`), Alembic |
| **Authentication & Security** | JWT (`python-jose`), Argon2id password hashing (`argon2-cffi` + `passlib`) |
| **Testing & Linting** | Pytest, `httpx` / FastAPI `TestClient`, `oxlint` |
| **Documentation & Tooling** | Swagger / OpenAPI (`/docs`), Git, GitHub |

---

## Features

### Customer Features
- **Account Registration & Login**: Register with name, email, password, and confirm-password validation; sign in to receive a signed JWT access token.
- **Browse Upcoming Events**: View upcoming events with category badges, event codes, venue, date/time, ticket price, and real-time seat availability.
- **Search & Multi-Filter Discovery**: Filter upcoming events via `GET /api/events/search` by keyword (`search`), event name, venue, category, start/end date range, and min/max ticket price, with instant result counts and empty-state reset.
- **Event Details & Ticket Booking**: Inspect full event details, choose ticket quantity (`>= 1` and `<= available_seats`), preview total price, submit bookings (`POST /api/events/{event_id}/book`), and see booking confirmation with refreshed seat counts. Sold-out and already-started events disable booking automatically.
- **My Bookings & Cancellation**: View personal booking history (`GET /api/bookings/me`) with snapshot ticket pricing, booking timestamps, and status (`confirmed` / `cancelled`), and cancel eligible upcoming bookings (`POST /api/bookings/{booking_id}/cancel`) with confirmation prompt and automatic seat restoration.

### Administrator Features
- **Admin Dashboard (`/admin`)**: Accessible only to authenticated users with `role="admin"`.
- **Create Event**: Publish upcoming events with unique event codes, venue, category, future schedule, price, seat capacity, and optional description.
- **Update Event**: Modify event details while preserving event code uniqueness.
- **Add Seats**: Increment available seat inventory for existing events.
- **Delete Event**: Safely remove unbooked events (events with existing bookings are protected with `409 Conflict`).

---
#login page 
<img width="1658" height="848" alt="ChatGPT Image Dec 13, 2026, 02_51_01 AM" src="https://github.com/user-attachments/assets/8d7d2aa6-85e8-44e0-9abc-917c342856ca" />
<img width="1537" height="813" alt="ChatGPT Image Dec 13, 2026, 02_50_53 AM" src="https://github.com/user-attachments/assets/df1c6b3d-989d-4926-98b8-2ec561fc930f" />

<img width="1655" height="812" alt="ChatGPT Image Dec 13, 2026, 02_50_41 AM" src="https://github.com/user-attachments/assets/20b28d4a-dd66-41c3-a925-fe08c81d0e5a" />


<img width="1577" height="876" alt="ChatGPT Image Dec 13, 2026, 02_50_32 AM" src="https://github.com/user-attachments/assets/da09589b-ecff-41a7-a2a7-6aa3d848dee4" />

## Project Folder Structure

```text
incubyte-event-booking/
├── backend/
│   ├── alembic/
│   │   ├── versions/
│   │   │   └── 0001_initial_schema.py
│   │   ├── env.py
│   │   └── script.py.mako
│   ├── app/
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   ├── dependencies.py
│   │   │   └── security.py
│   │   ├── routers/
│   │   │   ├── auth.py
│   │   │   ├── bookings.py
│   │   │   └── events.py
│   │   ├── services/
│   │   │   ├── auth_service.py
│   │   │   ├── booking_service.py
│   │   │   └── event_service.py
│   │   ├── database.py
│   │   ├── main.py
│   │   ├── models.py
│   │   └── schemas.py
│   ├── scripts/
│   │   ├── migrate_sqlite_to_postgres.py
│   │   └── seed_events.py
│   ├── tests/
│   │   ├── test_argon2_auth.py
│   │   ├── test_auth.py
│   │   ├── test_bookings.py
│   │   ├── test_database_layer.py
│   │   ├── test_events.py
│   │   ├── test_events_management.py
│   │   └── test_login.py
│   ├── .env.example
│   ├── alembic.ini
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── AdminEventForm.jsx
│   │   │   ├── ErrorMessage.jsx
│   │   │   ├── EventCard.jsx
│   │   │   ├── EventFilterBar.jsx
│   │   │   ├── Footer.jsx
│   │   │   ├── Layout.jsx
│   │   │   ├── LoadingSpinner.jsx
│   │   │   ├── Navbar.jsx
│   │   │   ├── ProtectedRoute.jsx
│   │   │   └── SuccessMessage.jsx
│   │   ├── context/
│   │   │   └── AuthContext.jsx
│   │   ├── pages/
│   │   │   ├── AdminDashboardPage.jsx
│   │   │   ├── EventDetailsPage.jsx
│   │   │   ├── HomePage.jsx
│   │   │   ├── LoginPage.jsx
│   │   │   ├── MyBookingsPage.jsx
│   │   │   └── RegisterPage.jsx
│   │   ├── services/
│   │   │   ├── api.js
│   │   │   ├── authService.js
│   │   │   ├── bookingService.js
│   │   │   └── eventService.js
│   │   ├── App.jsx
│   │   ├── index.css
│   │   └── main.jsx
│   ├── .env.example
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── prompts/
├── screenshots/
├── test-report/
├── .gitignore
└── README.md
```

---

## Installation & Configuration

### Prerequisites
- Python 3.10+ (developed with Python 3.13.7)
- Node.js 20+ & npm (developed with Node v24.14.0, npm 11.1.0)
- PostgreSQL 16 (local installation or Docker container)

### 1. Environment Variables (Safe Configuration)

Copy the example environment files and fill in your local values. **Never commit `.env` files or real credentials.**

**Backend (`backend/.env` from `backend/.env.example`):**
```env
APP_ENV=development
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/event_booking
JWT_SECRET_KEY=replace-with-a-strong-random-secret
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
```

**Frontend (`frontend/.env` from `frontend/.env.example`, optional in local dev because Vite proxies `/api` to `http://127.0.0.1:8000`):**
```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

> **Note:** `app/database.py` automatically normalizes `postgres://` and `postgresql://` URLs to `postgresql+psycopg://`, enforces `SET TIME ZONE 'UTC'` on PostgreSQL connections, and falls back to SQLite (`sqlite:///./event_booking.db`) if `DATABASE_URL` is unset.

### 2. Backend Setup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 3. Frontend Setup

```powershell
cd frontend
npm install
```

---

## Running Migrations, Seed Data, Servers & Tests

### Database Migrations (Alembic)

Apply schema migrations to the PostgreSQL database configured in `backend/.env`:

```powershell
cd backend
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\alembic.exe current
```

*(Optional — if migrating existing records from SQLite `backend/event_booking.db` to PostgreSQL idempotently:)*
```powershell
.\.venv\Scripts\python.exe scripts/migrate_sqlite_to_postgres.py
```

### Development Seed Data (Optional)

Insert 5 sample upcoming events (`conference`, `concert`, `sports`, `theatre`, `workshop`) idempotently in development:

```powershell
cd backend
.\.venv\Scripts\python.exe scripts/seed_events.py
```

### Start the Backend Server

```powershell
cd backend
.\.venv\Scripts\uvicorn.exe app.main:app --reload
```

- API Base URL: `http://127.0.0.1:8000`
- Swagger UI: `http://127.0.0.1:8000/docs`
- Health Check: `GET http://127.0.0.1:8000/health`

### Start the Frontend Dev Server

```powershell
cd frontend
npm run dev
```

- Application URL: `http://localhost:5173` (Vite proxies `/api/*` requests to `http://127.0.0.1:8000`).

### Run Tests, Lint & Build

**Backend Pytest Suite (default temporary SQLite per test):**
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

**Backend Pytest Suite against an isolated PostgreSQL test database:**
```powershell
cd backend
$env:TEST_DATABASE_URL="postgresql+psycopg://<user>:<password>@localhost:5432/eventpulse_test_db"
.\.venv\Scripts\python.exe -m pytest -v
Remove-Item Env:TEST_DATABASE_URL
```

**Frontend Lint & Production Build:**
```powershell
cd frontend
npm run lint
npm run build
```

---

## API Endpoint Documentation

All protected endpoints require an `Authorization: Bearer <jwt_token>` header obtained from `POST /api/auth/login`.

### Health
| Method | Endpoint | Access | Description |
| --- | --- | --- | --- |
| `GET` | `/health` | Public | Returns `{"status": "ok"}`. |

### Authentication (`/api/auth`)
| Method | Endpoint | Access | Description |
| --- | --- | --- | --- |
| `POST` | `/api/auth/register` | Public | Register a new user (`name`, `email`, `password`). Stores an Argon2id hash; returns `201 Created` (`id`, `name`, `email`, `role`) or `409 Conflict` on duplicate email. |
| `POST` | `/api/auth/login` | Public | Authenticate (`email`, `password`). Verifies Argon2id (or legacy bcrypt, transparently upgrading to Argon2id) and returns `200 OK` with `access_token` and `token_type: "bearer"`, or `401 Unauthorized`. |

### Events (`/api/events`)
| Method | Endpoint | Access | Description |
| --- | --- | --- | --- |
| `POST` | `/api/events` | Admin | Create an upcoming event (`event_code`, `name`, `venue`, `category`, future `date_time`, `ticket_price >= 0`, `available_seats > 0`, optional `description`). Returns `201 Created` or `409 Conflict` on duplicate `event_code`. |
| `GET` | `/api/events` | Authenticated | List upcoming events ordered chronologically; supports optional `search`, `category`, `location`, and `date` (`YYYY-MM-DD`). |
| `GET` | `/api/events/search` | Authenticated | Search upcoming events by `name`, `venue`, `search`, `category`, `start_date`, `end_date`, `min_price`, and `max_price`. |
| `GET` | `/api/events/{event_id}` | Authenticated | Retrieve event details by ID (`200 OK` or `404 Not Found`). |
| `PUT` | `/api/events/{event_id}` | Admin | Update an event's details while enforcing unique `event_code` (`200 OK`, `404 Not Found`, or `409 Conflict`). |
| `DELETE` | `/api/events/{event_id}` | Admin | Delete an event (`200 OK`). Rejects with `409 Conflict` if bookings reference the event. |
| `POST` | `/api/events/{event_id}/add-seats` | Admin | Atomically add seats (`{"seats": <positive integer>}`). Returns updated event (`200 OK`). |

### Bookings
| Method | Endpoint | Access | Description |
| --- | --- | --- | --- |
| `POST` | `/api/events/{event_id}/book` | Authenticated | Book tickets (`{"tickets": <int >= 1>}`) for an upcoming event. Atomically decrements `available_seats`, snapshots `price_per_ticket_at_booking` and `total_price`, and returns `201 Created`. |
| `GET` | `/api/bookings/me` | Authenticated | List bookings belonging to the authenticated user. |
| `POST` | `/api/bookings/{booking_id}/cancel` | Booking Owner | Cancel a confirmed booking before the event starts and restore seats exactly once (`200 OK`). Returns `403` for non-owners and `400` if already cancelled or past start time. |

---

## Verification & Test Results

Verified prior to finalizing documentation:

- **Backend Pytest Suite (against PostgreSQL `eventpulse_test_db`)**:
  - **94 passed, 0 failed, 1 warning** (`StarletteDeprecationWarning` from `fastapi/testclient.py`) in `75.65s`:
    - `tests/test_argon2_auth.py`: 5 passed (Argon2id hashing, login, legacy bcrypt upgrade, JWT auth)
    - `tests/test_auth.py`: 11 passed (registration validation & duplicate rejection)
    - `tests/test_bookings.py`: 18 passed (booking, seat decrement, price preservation, ownership, cancellation, past-event rejection)
    - `tests/test_database_layer.py`: 8 passed (relationships, FK/check/unique constraints, rollback, concurrent booking/cancellation safety, URL normalization)
    - `tests/test_events.py`: 27 passed (event creation, RBAC, upcoming listing, details, search/filter combinations)
    - `tests/test_events_management.py`: 18 passed (`/api/events/search` ranges, `PUT`, `DELETE`, `add-seats`)
    - `tests/test_login.py`: 7 passed (login, 401 errors, JWT claims)
- **Backend Live PostgreSQL End-to-End Check (`eventpulse_db`)**:
  - **10/10 checks passed** (Argon2id registration/login, JWT protection, search filters, admin CRUD + add-seats, booking/sold-out/cancellation + seat restoration, non-admin `403` enforcement).
- **Frontend Lint (`npm run lint`)**: **0 errors** (1 fast-refresh warning on `useAuth` in `src/context/AuthContext.jsx`).
- **Frontend Production Build (`npm run build`)**: **succeeded** (`103` modules bundled into `frontend/dist/`).
- **Deployment & Live Browser Walkthrough**: Production cloud deployment has not been executed yet, and manual end-to-end browser walkthroughs (with screenshots) remain to be captured locally.

---

## Screenshots

> Add captured screenshots to the `screenshots/` directory and update the image paths below before final submission.

- **Browse & Search Events** — `![Browse Events](screenshots/browse-events.png)` *(pending capture)*
- **Event Details & Ticket Booking** — `![Event Details](screenshots/event-details-booking.png)` *(pending capture)*
- **My Bookings & Cancellation** — `![My Bookings](screenshots/my-bookings.png)` *(pending capture)*
- **Admin Dashboard** — `![Admin Dashboard](screenshots/admin-dashboard.png)` *(pending capture)*
- **Swagger / OpenAPI Docs** — `![Swagger Docs](screenshots/swagger-docs.png)` *(pending capture)*

---

## My AI Usage

### AI Tools Used
- **Antigravity AI coding assistant**: Used interactively inside the IDE to write tests, implement backend and frontend modules, debug configuration, and verify test suites.
- *(Add any other AI tools used for this assessment, such as ChatGPT for initial roadmap brainstorming, and ensure raw unedited exports from every session are saved in `prompts/`.)*

### How AI Was Used
- **Test-Driven Development**: Generated Pytest suites first (`test_auth.py`, `test_login.py`, `test_events.py`, `test_bookings.py`, `test_events_management.py`, `test_argon2_auth.py`) and verified Red → Green cycles before implementing endpoints.
- **Backend & Database Engineering**: Assisted with FastAPI routers/services, SQLAlchemy models/constraints, atomic transaction updates to prevent overselling, Alembic migration setup, SQLite-to-PostgreSQL data migration scripts, and Argon2id hashing with transparent legacy bcrypt upgrades.
- **Frontend Implementation**: Scaffolded the React + Vite + Tailwind CSS application, Axios JWT interceptors, protected routing, search/filter controls, booking flow, My Bookings cancellation UI, and Admin Dashboard.
- **Verification**: Ran Pytest suites, database parity checks, `oxlint`, and `vite build` after changes and reviewed outputs directly.

### Reflection on Impact
> **[DRAFT — Review & Personalize Before Submission]**
>
> Using AI assistants accelerated boilerplate setup (FastAPI routing structure, Tailwind CSS layouts, and parameterized Pytest cases) so I could spend more time validating business rules, transaction atomicity, and edge cases like simultaneous bookings, past-event guards, and legacy password upgrades. Reviewing AI-generated code against the assessment specification caught important integration details—such as aligning endpoint routes with the kata spec, ensuring PostgreSQL timezone consistency, and configuring the Vite `/api` dev proxy—reinforcing that AI output must always be verified with real tests rather than trusted blindly.
