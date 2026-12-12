# Test Report – EventPulse Event Ticket Booking System

**Project:** EventPulse – Event Ticket Booking System  
**Assessment:** Incubyte TDD Kata: Event Ticket Booking System  
**Report Date:** December 13, 2026  

---

## 1. Testing Overview

This report documents all observed verification results across the EventPulse backend and frontend, clearly separated into three categories:

1. **Automated Backend Test Suite (Pytest)**: 94 unit and API integration tests executed against PostgreSQL 16 (`eventpulse_test_db`), plus SQLite constraint/concurrency checks.
2. **Backend Live Database End-to-End API Checks**: 10 sequential end-to-end API checks executed against the live PostgreSQL application database (`eventpulse_db`).
3. **Frontend Static & Build Verification + Manual Browser Checklist**: `oxlint` and `vite build` results observed directly, alongside the browser verification items that remain **pending manual execution** (automated Chrome DevTools execution was blocked in this environment).

---

## 2. Backend Testing Environment

| Component | Version / Configuration |
| --- | --- |
| **Language & Runtime** | Python `3.13.7` (virtual environment `backend/.venv`) |
| **Web Framework** | FastAPI `0.168.0` (`TestClient` via `httpx==0.29.0`) |
| **Database** | PostgreSQL `16.16` (Docker container `eventpulse-postgres`, `psycopg==3.3.10`) |
| **ORM & Migrations** | SQLAlchemy `2.1.10`, Alembic `1.20.1` |
| **Password Hashing** | Argon2id (`argon2-cffi==25.1.0`, `passlib==1.9.6`) with legacy bcrypt verification |
| **Test Runner** | Pytest `9.2.0` (`TEST_DATABASE_URL` pointing to `eventpulse_test_db`) |

---

## 3. Backend Automated Test Results (Pytest)

**Command executed (from `backend/`):**
```powershell
$env:TEST_DATABASE_URL="postgresql+psycopg://<user>:<password>@localhost:5432/eventpulse_test_db"
.\.venv\Scripts\python.exe -m pytest -v
```

**Observed Summary:**
- **Total Collected:** `94`
- **Passed:** `94`
- **Failed:** `0`
- **Skipped:** `0`
- **Warnings:** `1` (`StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated; install httpx2 instead.` in `fastapi/testclient.py:1`)
- **Duration:** `75.65s` (`0:01:15`)

---

## 4. Automated Test Breakdown by File

| Test File | Passed | Failed | Scope Covered |
| --- | ---: | ---: | --- |
| `tests/test_argon2_auth.py` | 5 | 0 | Argon2id hash storage on registration, correct/incorrect password login, legacy bcrypt login & transparent upgrade to Argon2id, JWT access on protected routes |
| `tests/test_auth.py` | 11 | 0 | `POST /api/auth/register` success, password hiding, duplicate email `409`, missing fields `422`, malformed email `422` |
| `tests/test_bookings.py` | 18 | 0 | `POST /api/events/{id}/book`, `GET /api/bookings/me`, `POST /api/bookings/{id}/cancel`, seat decrement/restoration, ticket count validation, overbooking/past-event rejection, ownership enforcement, double-cancel prevention, historical price preservation |
| `tests/test_database_layer.py` | 8 | 0 | ORM relationships, SQLite `PRAGMA foreign_keys=ON`, unique & `CheckConstraint` enforcement, transaction rollback on failure, simultaneous booking/cancellation concurrency safety, database URL normalization |
| `tests/test_events.py` | 27 | 0 | `POST /api/events`, `GET /api/events`, `GET /api/events/{id}`, admin-only RBAC (`401`/`403`), unique `event_code`, mandatory fields, positive seat capacity, search/filter by name/description/category/location/date, past-event exclusion |
| `tests/test_events_management.py` | 18 | 0 | `GET /api/events/search` (name, venue, category, date range, price range, invalid range rejection, auth), `PUT /api/events/{id}`, `DELETE /api/events/{id}` (safe `409` when bookings exist), `POST /api/events/{id}/add-seats` |
| `tests/test_login.py` | 7 | 0 | `POST /api/auth/login` `200` / `401` / `422`, valid `HS256` JWT structure and claims (`sub`, `exp`), no password exposure |
| **Total** | **94** | **0** | **All backend modules verified** |

---

## 5. Backend Live PostgreSQL End-to-End API Checks

Executed sequentially via FastAPI `TestClient(app)` directly against the live application database (`eventpulse_db` on PostgreSQL 16) using temporary test users and temporary test events, followed by full cleanup restoring the baseline (`2` users, `5` events, `0` bookings):

| # | Check | Status |
| --- | --- | --- |
| 1 | User & admin registration and login against PostgreSQL (`201` / `200`) | **Passed** |
| 2 | Argon2id (`$argon2id$`) hash verification in PostgreSQL `users` table | **Passed** |
| 3 | JWT protection on `/api/events`, `/api/events/search`, `/api/bookings/me` (`401` unauthenticated) | **Passed** |
| 4 | Event listing (`5` existing events) and `/api/events/search` filtering | **Passed** |
| 5 | Admin event creation (`201`), update (`200`), adding seats (`200`), and unbooked deletion (`200` -> `404`) | **Passed** |
| 6 | Booking validation (`tickets=0` -> `422`) and valid booking (`tickets=5` -> `201`, `total_price=150.0`) | **Passed** |
| 7 | Insufficient-seat (`400`) and sold-out (`400`) booking rejections | **Passed** |
| 8 | Viewing logged-in user's bookings via `GET /api/bookings/me` (`200`) | **Passed** |
| 9 | Protected delete rejection on booked event (`409`) and booking cancellation (`200`) restoring seats (`5`) | **Passed** |
| 10 | Non-admin user blocked (`403`) from `POST`, `PUT`, `DELETE`, and `add-seats` admin endpoints | **Passed** |

**Result:** **10/10 Passed**

---

## 6. Frontend Lint Results

**Command executed (from `frontend/`):**
```powershell
npm run lint
```

**Observed Result (`oxlint` across 24 files, 104 rules):**
- **Errors:** `0`
- **Warnings:** `1` (pre-existing `react(only-export-components)` warning on `useAuth` export in `src/context/AuthContext.jsx:75`)

---

## 7. Frontend Production Build Results

**Command executed (from `frontend/`):**
```powershell
npm run build
```

**Observed Result (`vite build` v8.4.2):**
- **Status:** **Passed** (`exit code 0`)
- **Modules Transformed:** `103`
- **Output Bundle (`frontend/dist/`):**
  - `dist/index.html` (`0.46 kB`)
  - `dist/assets/index-0pAwnXZa.css` (`28.07 kB`)
  - `dist/assets/index-Bhlp19g_.js` (`380.42 kB`)
- **Build Time:** `1.69s`

---

## 8. Manual Browser Verification (Customer Flows)

> **Status:** **Not Yet Executed in Browser**  
> Automated browser verification via Chrome DevTools MCP was **blocked** because Chrome remote debugging was unavailable (`DevToolsActivePort` not found at `C:\Users\Admin\AppData\Local\Google\Chrome\User Data\DevToolsActivePort`). No interactive browser test results are claimed below.

Manual checks to execute and record locally with both `uvicorn app.main:app --reload` (`backend/`) and `npm run dev` (`frontend/`) running:

| # | Flow | Status |
| --- | --- | --- |
| 1 | Login (valid credentials redirect to `/`, invalid credentials show error) | Pending manual verification |
| 2 | Event browsing and filtering (`search`, `name`, `venue`, `category`, dates, prices, Apply/Clear) | Pending manual verification |
| 3 | Event details view (`/events/:id` fields, price, available seats, sold-out/started guard) | Pending manual verification |
| 4 | Ticket booking & confirmation (quantity validation, booking banner, seat count decrement) | Pending manual verification |
| 5 | My Bookings (`/bookings` list showing event details, pricing, status) | Pending manual verification |
| 6 | Cancellation & seat restoration (confirmation prompt, status → `cancelled`, seats restored) | Pending manual verification |

---

## 9. Admin Browser Verification

> **Status:** **0 Checks Executed in Browser**  
> All admin API endpoints (`POST /api/events`, `PUT /api/events/{id}`, `DELETE /api/events/{id}`, `POST /api/events/{id}/add-seats`, and non-admin `403` enforcement) passed in automated Pytest and PostgreSQL E2E checks (Sections 4–5). Interactive browser verification of `/admin` has **not yet been executed** due to the Chrome DevTools connection block noted in Section 8.

Admin UI checks pending manual browser verification:
- Admin access to `/admin` (and non-admin redirect away from `/admin`)
- Creating an event from the Admin Dashboard form
- Editing an existing event from the Admin Dashboard
- Adding seats to an existing event and confirming updated inventory
- Deleting an unbooked event (and verifying error display when deleting an event with bookings)

---

## 10. Known Warnings & Limitations

1. **Starlette `TestClient` Deprecation Warning**: `fastapi/testclient.py:1` emits `StarletteDeprecationWarning` regarding `httpx` vs `httpx2` during Pytest runs (`1` warning; does not affect runtime or test outcomes).
2. **`oxlint` Fast-Refresh Warning**: `src/context/AuthContext.jsx:75` emits `1` non-blocking `react(only-export-components)` warning because `AuthProvider` and `useAuth` share a file.
3. **Browser Testing Gap**: Interactive Chrome UI verification (customer and admin flows, plus browser console/network inspection) remains pending manual execution because Chrome DevTools remote debugging was not active in this environment.
4. **No Automated Frontend Component/E2E Suite**: Frontend verification currently covers static linting (`oxlint`) and Vite production bundling (`vite build`), without a Vitest or Playwright browser suite.
5. **Local Environment Only**: Production cloud deployment has not been performed yet; `README.md` screenshots and raw prompt exports in `prompts/` remain to be added by the author before submission.
