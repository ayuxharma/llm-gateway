import hashlib
import json
import logging
import os

from dotenv import load_dotenv
from redis import Redis
from redis.exceptions import RedisError

load_dotenv()

logger = logging.getLogger(__name__)
CACHE_TTL_SECONDS = 300

redis_client = Redis.from_url(
    os.getenv("REDIS_URL", "redis://127.0.0.1:6379/0"),
    decode_responses=True,
    socket_connect_timeout=1,
    socket_timeout=1,
)


def exact_cache_key(
    api_key_id: int,
    model: str,
    prompt: str,
    max_output_tokens: int,
) -> str:
    payload = json.dumps([model, prompt, max_output_tokens])
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    return f"llm:exact:v1:{api_key_id}:{digest}"


def get_cached_answer(key: str) -> tuple[str, str] | None:
    try:
        value = redis_client.get(key)
    except RedisError:
        logger.warning("Redis cache read failed")
        return None

    if value is None:
        return None

    try:
        entry = json.loads(value)
        answer = entry["answer"]
        model = entry["model"]
    except (ValueError, TypeError, KeyError):
        logger.warning("Invalid Redis cache entry")
        return None

    if isinstance(answer, str) and isinstance(model, str):
        return answer, model
    return None


def save_cached_answer(key: str, answer: str, model: str) -> None:
    value = json.dumps({"answer": answer, "model": model})

    try:
        redis_client.set(key, value, ex=CACHE_TTL_SECONDS)
    except RedisError:
        logger.warning("Redis cache write failed")