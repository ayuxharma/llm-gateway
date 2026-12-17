from decimal import Decimal
from uuid import UUID, uuid4

from time import perf_counter

import psycopg
from fastapi import Depends, FastAPI, HTTPException
from google.genai import errors
from pydantic import BaseModel, Field

from app.auth import require_api_key
from app.db import connect_db
from app.usage import router as usage_router

from typing import Annotated, Literal

from app.cache import exact_cache_key, get_cached_answer, save_cached_answer
from app.gemini import MODEL, GenerationResult, generate_text

app = FastAPI(title="LLM Gateway")

app.include_router(usage_router)

# Standard paid rates for text requests on Gemini 3.1 Flash-Lite.
INPUT_USD_PER_MILLION = Decimal("0.25")
OUTPUT_USD_PER_MILLION = Decimal("1.50")


class GenerateRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=8_000, pattern=r"\S")
    max_output_tokens: int = Field(default=256, ge=1, le=1_024)

class TokenUsage(BaseModel):
    prompt_tokens: int
    output_tokens: int
    thinking_tokens: int
    total_tokens: int
    estimated_cost_usd: Decimal


class GenerateResponse(BaseModel):
    request_id: UUID
    answer: str
    model: str
    cache_status: Literal["miss", "exact"]
    usage: TokenUsage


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


@app.post("/v1/generate")
def generate(
    body: GenerateRequest,
    api_key_id: Annotated[int, Depends(require_api_key)],
) -> GenerateResponse:
    request_id = uuid4()
    cache_key = exact_cache_key(
        api_key_id, MODEL, body.prompt, body.max_output_tokens
    )
    cached = get_cached_answer(cache_key)
    cache_status: Literal["miss", "exact"]

    if cached is None:
        cache_status = "miss"
        started_at = perf_counter()

        try:
            result = generate_text(
                body.prompt,
                max_output_tokens=body.max_output_tokens,
            )
        except (errors.APIError, RuntimeError) as exc:
            raise HTTPException(
                status_code=502,
                detail="Gemini could not complete the request",
            ) from exc

        latency_ms = round((perf_counter() - started_at) * 1_000)
    else:
        cache_status = "exact"
        answer, model = cached
        result = GenerationResult(
            answer=answer,
            model=model,
            prompt_tokens=0,
            output_tokens=0,
            thinking_tokens=0,
            total_tokens=0,
        )
        latency_ms = 0

    estimated_cost = (
        result.prompt_tokens * INPUT_USD_PER_MILLION
        + (result.output_tokens + result.thinking_tokens) * OUTPUT_USD_PER_MILLION
    ) / 1_000_000

    try:
        with connect_db() as connection:
            connection.execute(
                """
                INSERT INTO usage_events (
                    request_id, api_key_id, model, prompt_tokens,
                    output_tokens, thinking_tokens, total_tokens,
                    estimated_cost_usd, latency_ms, cache_status
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    request_id,
                    api_key_id,
                    result.model,
                    result.prompt_tokens,
                    result.output_tokens,
                    result.thinking_tokens,
                    result.total_tokens,
                    estimated_cost,
                    latency_ms,
                    cache_status,
                ),
            )
    except psycopg.Error as exc:
        raise HTTPException(
            status_code=503,
            detail="Could not save usage in Postgres",
        ) from exc

    if cached is None:
        save_cached_answer(cache_key, result.answer, result.model)

    return GenerateResponse(
        request_id=request_id,
        answer=result.answer,
        model=result.model,
        cache_status=cache_status,
        usage=TokenUsage(
            prompt_tokens=result.prompt_tokens,
            output_tokens=result.output_tokens,
            thinking_tokens=result.thinking_tokens,
            total_tokens=result.total_tokens,
            estimated_cost_usd=estimated_cost,
        ),
    )