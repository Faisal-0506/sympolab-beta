# SympoLab Backend

FastAPI service for the SympoLab website and CMS.

## Setup

1. Create and activate a virtual environment.
2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and set your PostgreSQL connection string.
4. Start the API from this directory:

   ```bash
   uvicorn app.main:app --reload
   ```

5. Open the interactive API documentation at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

## Initial endpoints

- `GET /` — API welcome response.
- `GET /api/v1/health` — checks API and database connectivity.

The initial backend foundation is intentionally small. CMS models, migrations, admin authentication, media uploads, and content endpoints will be added in subsequent implementation steps.
