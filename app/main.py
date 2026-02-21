from fastapi import FastAPI
from contextlib import asynccontextmanager
import os
from db.models import Base
import uvicorn
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncEngine
from scripts.adder import router_adder
from llm.router import router_llm


@asynccontextmanager
async def lifespan(app: FastAPI):
    db_url = os.getenv(
        "DB_URL",
        "postgresql+asyncpg://postgres:password@localhost:5432/postgres"
    )

    engine: AsyncEngine = create_async_engine(
        db_url,
        echo=False,                     # можно включить True для отладки
        pool_pre_ping=True,             # полезно для долгоживущих контейнеров
    )

    # 1. Создаём расширение vector
    async with engine.connect() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await conn.commit()

    # 2. Создаём таблицы (правильный асинхронный способ)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    app.state.engine = engine

    yield

    # 3. Корректное закрытие
    await engine.dispose()


api = FastAPI(lifespan=lifespan)

api.include_router(router_adder)
api.include_router(router_llm)


if __name__ == '__main__':
    uvicorn.run(
        "main:api",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )

