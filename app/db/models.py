from sqlalchemy.orm import DeclarativeBase, mapped_column, Mapped
from sqlalchemy import func
from datetime import datetime
from pgvector.sqlalchemy import Vector

class Base(DeclarativeBase):
    __abstract__ = True

    id: Mapped[int] = mapped_column(autoincrement=True, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

class Embeds(Base):
    __tablename__ = 'embeds'

    text: Mapped[str]
    embedding: Mapped[list[float]] = mapped_column(Vector(1536))

    
class ChatMessage(Base):
    __tablename__ = "chat_messages"

    user: Mapped[str]
    role: Mapped[str]
    content: Mapped[str]

