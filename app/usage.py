from typing import Annotated

import psycopg
from fastapi import APIRouter, Depends, HTTPException
from psycopg.rows import dict_row

from app.auth import require_api_key
from app.db import connect_db

router = APIRouter(prefix="/v1/usage", tags=["usage"])


@router.get("/summary")
def usage_summary(api_key_id: Annotated[int, Depends(require_api_key)]):
    try:
        with connect_db() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    SELECT count(*) AS request_count,
                           coalesce(sum(total_tokens), 0) AS total_tokens,
                           coalesce(sum(estimated_cost_usd), 0)::text AS estimated_cost_usd
                    FROM usage_events
                    WHERE api_key_id = %s
                    """,
                    (api_key_id,),
                )
                return cursor.fetchone()
    except psycopg.Error as exc:
        raise HTTPException(503, "Could not read usage from Postgres") from exc


@router.get("/recent")
def recent_usage(api_key_id: Annotated[int, Depends(require_api_key)]):
    try:
        with connect_db() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    SELECT request_id, model, total_tokens,
                           estimated_cost_usd::text AS estimated_cost_usd,
                           latency_ms, created_at, cache_status
                    FROM usage_events
                    WHERE api_key_id = %s
                    ORDER BY created_at DESC, request_id DESC
                    LIMIT 20
                    """,
                    (api_key_id,),
                )
                return {"requests": cursor.fetchall()}
    except psycopg.Error as exc:
        raise HTTPException(503, "Could not read usage from Postgres") from exc