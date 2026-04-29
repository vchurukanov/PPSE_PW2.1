from __future__ import annotations

import os
import secrets
import string
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, status
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, HttpUrl
from redis.asyncio import Redis

CODE_LENGTH = 6
ALPHABET = string.ascii_letters + string.digits

REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_DB = int(os.getenv("REDIS_DB", "0"))
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", "")
SHORT_URL_TTL_SECONDS = int(os.getenv("SHORT_URL_TTL_SECONDS", "86400"))


def build_redis_client() -> Redis:
    return Redis(
        host=REDIS_HOST,
        port=REDIS_PORT,
        db=REDIS_DB,
        password=REDIS_PASSWORD or None,
        decode_responses=True,
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.redis = build_redis_client()
    yield
    await app.state.redis.close()


app = FastAPI(title="URL Shortener", version="1.0.0", lifespan=lifespan)


class ShortenRequest(BaseModel):
    url: HttpUrl


class ShortenResponse(BaseModel):
    short_code: str
    url: str


class StatsResponse(BaseModel):
    short_code: str
    url: str
    clicks: int


def generate_code() -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(CODE_LENGTH))


async def reserve_unique_code(redis: Redis) -> str:
    for _ in range(20):
        short_code = generate_code()
        url_key = f"short:url:{short_code}"

        exists = await redis.exists(url_key)
        if not exists:
            return short_code

    raise HTTPException(status_code=500, detail="Не вдалося згенерувати унікальний код")


@app.post("/shorten", response_model=ShortenResponse)
async def shorten(payload: ShortenRequest) -> ShortenResponse:
    redis: Redis = app.state.redis
    short_code = await reserve_unique_code(redis)

    url_key = f"short:url:{short_code}"
    clicks_key = f"short:clicks:{short_code}"

    pipe = redis.pipeline(transaction=True)
    pipe.set(url_key, str(payload.url), ex=SHORT_URL_TTL_SECONDS)
    pipe.set(clicks_key, 0, ex=SHORT_URL_TTL_SECONDS)
    await pipe.execute()

    return ShortenResponse(short_code=short_code, url=str(payload.url))


@app.get("/{short_code}")
async def redirect_to_url(short_code: str):
    if len(short_code) != CODE_LENGTH or not short_code.isalnum():
        raise HTTPException(status_code=400, detail="Некоректний short_code")

    redis: Redis = app.state.redis
    url_key = f"short:url:{short_code}"
    clicks_key = f"short:clicks:{short_code}"

    original_url = await redis.get(url_key)
    if not original_url:
        raise HTTPException(status_code=404, detail="Короткий код не знайдено")

    pipe = redis.pipeline(transaction=True)
    pipe.incr(clicks_key)
    pipe.expire(clicks_key, SHORT_URL_TTL_SECONDS)
    await pipe.execute()

    return RedirectResponse(url=original_url, status_code=status.HTTP_301_MOVED_PERMANENTLY)


@app.get("/stats/{short_code}", response_model=StatsResponse)
async def stats(short_code: str) -> StatsResponse:
    if len(short_code) != CODE_LENGTH or not short_code.isalnum():
        raise HTTPException(status_code=400, detail="Некоректний short_code")

    redis: Redis = app.state.redis
    url_key = f"short:url:{short_code}"
    clicks_key = f"short:clicks:{short_code}"

    original_url = await redis.get(url_key)
    if not original_url:
        raise HTTPException(status_code=404, detail="Короткий код не знайдено")

    clicks_raw = await redis.get(clicks_key)
    clicks = int(clicks_raw or 0)

    return StatsResponse(short_code=short_code, url=original_url, clicks=clicks)


@app.get("/health")
async def health():
    redis: Redis = app.state.redis

    try:
        await redis.ping()
    except Exception as exc:  # pragma: no cover
        raise HTTPException(status_code=503, detail=f"Redis недоступний: {exc}")

    return {"status": "ok"}
