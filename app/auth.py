import hashlib
from typing import Annotated

import psycopg
from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader

from app.db import connect_db

gateway_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def require_api_key(
    raw_key: Annotated[str | None, Security(gateway_key_header)],
) -> int:
    if not raw_key:
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing gateway API key",
            headers={"WWW-Authenticate": "APIKey"},
        )

    key_hash = hashlib.sha256(raw_key.encode("utf-8")).hexdigest()

    try:
        with connect_db() as connection:
            row = connection.execute(
                """
                SELECT id
                FROM api_keys
                WHERE key_hash = %s AND active = TRUE
                """,
                (key_hash,),
            ).fetchone()
    except psycopg.Error as exc:
        raise HTTPException(
            status_code=503,
            detail="Postgres unavailable",
        ) from exc

    if row is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing gateway API key",
            headers={"WWW-Authenticate": "APIKey"},
        )

    return row[0]