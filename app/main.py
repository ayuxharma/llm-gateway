import psycopg
from fastapi import FastAPI, HTTPException

from app.db import connect_db

app = FastAPI(title="LLM Gateway")


@app.get("/health")
def health() -> dict[str, str]:
    try:
        with connect_db() as connection:
            connection.execute("SELECT 1")
    except psycopg.Error as exc:
        raise HTTPException(
            status_code=503,
            detail="Postgres unavailable",
        ) from exc

    return {"status": "ok", "database": "ok"}