from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from src.database.postgres import engine
from src.routes.post_router import router as post_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    yield
    await engine.dispose()


def create_app() -> FastAPI:
    application = FastAPI(
        title="Promcombo API",
        description="FastAPI PostgreSQL 기반 게시글 API",
        version="0.1.0",
        lifespan=lifespan,
    )

    @application.get("/health", tags=["health"])
    async def health_check() -> dict[str, str]:
        """서버 상태를 확인합니다."""
        return {"status": "ok"}

    application.include_router(post_router)

    return application


app = create_app()
