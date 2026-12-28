# SympoLab Backend

FastAPI backend for the SympoLab website and CMS.

## Local setup

1. Create and activate a virtual environment.
2. Install dependencies: `pip install -r requirements.txt`.
3. Copy `.env.example` to `.env`; set a PostgreSQL `DATABASE_URL` and a long random `SECRET_KEY`.
4. Run database migrations: `alembic upgrade head`.
5. Create the first admin: `python scripts/create_admin.py`.
6. Start the API: `uvicorn app.main:app --reload`.
7. Open `http://127.0.0.1:8000/docs`.

## Initial endpoints

- `GET /` — API welcome response.
- `GET /api/v1/health` — API/database health.
- `POST /api/v1/auth/login` — OAuth2 password login (enter the admin email in the username field).
- `GET /api/v1/auth/me` — current admin profile; requires a Bearer token.

## Database

SQLAlchemy models cover admin users, flexible page sections/content blocks, services/features, workflow steps, team members, contact settings, and inquiries. Alembic manages schema changes. The initial revision creates the current metadata schema.

## Security notes

- Never commit `.env`, real credentials, database passwords, or JWT secrets.
- Change `SECRET_KEY` before running outside local development.
- The first-admin script requires a password of at least 12 characters.
- Bearer access tokens are implemented. Refresh-token rotation, rate limiting, password reset, and audit logging remain future hardening tasks.
