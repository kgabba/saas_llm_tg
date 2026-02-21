from collections.abc import AsyncGenerator
import os
from sqlalchemy import select, delete, desc, insert, update, text
from contextlib import asynccontextmanager
from db.models import ChatMessage, UserSession, Order
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.ext.asyncio import AsyncConnection

engine = create_async_engine(os.getenv("DB_URL"), pool_pre_ping=True)
DB_URL = os.getenv("DB_URL")

@asynccontextmanager
async def conn_to_db() -> AsyncConnection:
    conn: AsyncConnection = await engine.connect()
    try:
        yield conn
        await conn.commit()
    except Exception:
        await conn.rollback()
        raise
    finally:
        await conn.close()


async def get_last_messages(conn, user: str, limit: int = 10):
    stmt = (
        select(ChatMessage)
        .where(ChatMessage.user == user)
        .order_by(desc(ChatMessage.created_at))
        .limit(limit)
    )
    result = await conn.execute(stmt)
    rows = result.scalars().all()
    return list(reversed(rows))


async def save_message_and_trim(conn, user: str, role: str, content: str, keep: int = 10):
    # вставка
    await conn.execute(
        insert(ChatMessage).values(
            user=user,
            role=role,
            content=content
        )
    )
    # удаление старых
    subquery = (
        select(ChatMessage.id)
        .where(ChatMessage.user == user)
        .order_by(desc(ChatMessage.created_at))
        .offset(keep)
    )
    await conn.execute(
        delete(ChatMessage).where(ChatMessage.id.in_(subquery))
    )


async def get_user_state(conn, user: str) -> str:
    stmt = select(UserSession.state).where(UserSession.user == user)
    result = await conn.execute(stmt)
    state = result.scalar_one_or_none()

    if state is None:
        await conn.execute(insert(UserSession).values(user=user, state="browsing"))
        await conn.commit()           # ← важно!
        return "browsing"
    
    return state


async def set_user_state(conn, user: str, state: str):
    await conn.execute(
        update(UserSession)
        .where(UserSession.user == user)
        .values(state=state)
    )


async def create_order(conn, user: str, history_text: str):
    await conn.execute(
        insert(Order).values(
            user=user,
            details=history_text
        )
    )

async def get_db_conn() -> AsyncGenerator[AsyncConnection, None]:
    async with conn_to_db() as conn:          # ← используем уже существующий cm
        yield conn