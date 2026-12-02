# Job Application & Queue Tracker API

A production-ready RESTful backend service built with **FastAPI**, **SQLAlchemy**, **JWT Authentication**, and **Role-Based Access Control (RBAC)** to track candidate job applications, enforce queue integrity, and generate real-time pipeline metrics.

## Features
- **JWT Authentication & RBAC:** User registration (`/register`) and OAuth2 bearer token login (`/login`) with bcrypt password hashing and role-based permissions (`applier` vs. `reviewer`).
- **Audit Ownership (`created_by`):** Automatically tags every submitted application with the authenticated applier's username.
- **Full CRUD & Pagination:** Create, filter, paginate (`total`, `skip`, `limit`, `items`), update (`PATCH`), and reviewer-restricted delete (`DELETE`) endpoints.
- **Data Validation & Integrity:** Strict `Enum` validation (`Submitted`, `Interview`, `Rejected`, `Offer`), whitespace sanitization, and `409 Conflict` duplicate submission prevention.
- **Queue Analytics:** Aggregated status breakdown endpoint (`/applications/stats/summary`).
- **Database Flexibility & Containerization:** Local SQLite with seamless PostgreSQL (`DATABASE_URL`) switching and Docker deployment support.
- **Automated Testing:** End-to-end `pytest` suite covering auth, RBAC permissions, duplicate blocking, and CRUD lifecycles.

## Project Structure
```text
├── main.py            # FastAPI routes & application entrypoint
├── models.py          # SQLAlchemy ORM models (User, Application)
├── schemas.py         # Pydantic V2 validation & pagination schemas
├── auth.py            # Password hashing, JWT tokens & RBAC dependencies
├── database.py        # Database engine & session management
├── test_main.py       # Automated pytest test suite
├── Dockerfile         # Container build configuration
└── requirements.txt   # Pinned Python dependencies