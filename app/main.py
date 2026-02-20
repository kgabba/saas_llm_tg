from fastapi import FastAPI
from contextlib import asynccontextmanager
import os
from db.models import Base
import uvicorn
from sqlalchemy import create_engine, text
from scripts.adder import router_adder
from llm.router import router_llm


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.url = os.getenv(
        "DB_URL",
        "postgresql://postgres:password@localhost:5432/postgres"
    )

    app.state.engine = create_engine(app.state.url)

    # не работает без этого поле vector в PostgreSQL
    with app.state.engine.connect() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        conn.commit()

    # создаём таблицы
    Base.metadata.create_all(app.state.engine)

    yield

    # корректно закрываем engine
    app.state.engine.dispose()


api = FastAPI(lifespan=lifespan)

api.include_router(router_adder)
api.include_router(router_llm)

if __name__ == '__main__':
    uvicorn.run(app='main:api', host='0.0.0.0', port=8000, reload=True)


