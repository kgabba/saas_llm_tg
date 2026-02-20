import os
from sqlalchemy import create_engine,select, delete, desc, insert
from db.models import ChatMessage
engine = create_engine(os.getenv("DB_URL"), pool_pre_ping=True)

DB_URL = os.getenv("DB_URL")

#подключение к бд
def conn_to_db():
    conn = engine.connect()
    trans = conn.begin()
    try:
        yield conn
        trans.commit()
    except:
        trans.rollback()
        raise
    finally:
        conn.close()

#история сообщений для контекстного окна
def get_last_messages(db, user: str, limit: int = 10):
    stmt = (
        select(ChatMessage)
        .where(ChatMessage.user == user)
        .order_by(desc(ChatMessage.created_at))
        .limit(limit)
    )

    result = db.execute(stmt).scalars().all()
    return list(reversed(result))

#удаление старых сообщений
def save_message_and_trim(conn, user: str, role: str, content: str, keep: int = 10):
    # вставка
    conn.execute(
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

    conn.execute(
        delete(ChatMessage)
        .where(ChatMessage.id.in_(subquery))
    )