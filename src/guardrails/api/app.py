"""The Stage 03 control API exposes a health route."""

import sqlite3
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, closing
from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel
from starlette.middleware.trustedhost import TrustedHostMiddleware


class HealthStatus(BaseModel):
    status: Literal["ok"] = "ok"
    stage: Literal["scaffold"] = "scaffold"
    execution_enabled: Literal[False] = False


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    # Check the standard-library SQLite backend without creating an evidence store.
    with closing(sqlite3.connect(":memory:")) as connection:
        connection.execute("SELECT 1").fetchone()
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="AI Agent Guardrails",
        lifespan=lifespan,
        openapi_url=None,
        docs_url=None,
        redoc_url=None,
        redirect_slashes=False,
    )
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    @app.get("/health")
    async def health() -> HealthStatus:
        return HealthStatus()

    return app
