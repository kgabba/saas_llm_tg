import os
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
import io
from typing import List
from pypdf import PdfReader
import docx  # python-docx
from sqlalchemy import text
from db.models import UserSession

API_KEY = os.getenv("API_KEY")
#BASE_URL = "https://aleron-llm.neuraldeep.tech/"

# LLM (для диалогов, не обязателен для эмбеддингов)
llm = ChatOpenAI(
    model="gpt-4o-mini",
    api_key=API_KEY,
    #base_url=BASE_URL,
    temperature=0
)

# Модель эмбеддингов 
embeddings_model = OpenAIEmbeddings(
    model="text-embedding-3-small",   
    api_key=API_KEY
    #base_url=BASE_URL,
)

# Разбивка текста на чанки
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=800,     # размер чанка (символы)
    chunk_overlap=200,  # перекрытие
)



async def chunk_and_embed_to_db(text_data: str, conn):

    docs = text_splitter.create_documents([text_data])
    chunks = [d.page_content for d in docs]

    vectors = embeddings_model.embed_documents(chunks)
    for chunk, vec in zip(chunks, vectors):
        vec_str = "[" + ",".join(map(str, vec)) + "]"   # лучше map(str, vec) чем str(x) в цикле

        await conn.execute(                             # ← добавить await
            text("""
            INSERT INTO embeds (text, embedding)
            VALUES (:text, CAST(:embedding AS vector))
            """),
            {"text": chunk, "embedding": vec_str},
        )

    await conn.commit()                                 # ← добавить await
    return len(chunks)


async def get_top_k_chunks(question: str, conn, k: int = 3) -> list[str]:
    q_vec = embeddings_model.embed_query(question)
    q_vec_str = "[" + ",".join(str(x) for x in q_vec) + "]"

    result = await conn.execute(
    text("""
        SELECT text
        FROM embeds
        ORDER BY embedding <-> CAST(:embedding AS vector)
        LIMIT :limit
    """),
    {
        "embedding": q_vec_str,
        "limit": k,
    },
    )
    rows = result.fetchall()
    return [r[0] for r in rows]


def _extract_text_from_pdf(file_bytes: bytes) -> str:
    """Простое извлечение текста из PDF."""
    reader = PdfReader(io.BytesIO(file_bytes))
    pages_text: List[str] = []
    for page in reader.pages:
        try:
            txt = page.extract_text() or ""
        except Exception:
            txt = ""
        if txt:
            pages_text.append(txt)
    return "\n\n".join(pages_text)


def _extract_text_from_docx(file_bytes: bytes) -> str:
    """Извлекаем параграфы и таблицы из DOCX."""
    document = docx.Document(io.BytesIO(file_bytes))
    parts: List[str] = []

    # Параграфы
    for p in document.paragraphs:
        text = p.text.strip()
        if text:
            parts.append(text)

    # Таблицы – разворачиваем строки в текст
    for table in document.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells]
            row_text = " | ".join([c for c in cells if c])
            if row_text:
                parts.append(row_text)

    return "\n".join(parts)


def extract_text_from_bytes(file_bytes: bytes, filename: str) -> str:
    """Определяем тип файла по расширению и вытаскиваем текст."""
    lower_name = filename.lower()

    if lower_name.endswith(".pdf"):
        return _extract_text_from_pdf(file_bytes)
    if lower_name.endswith(".docx"):
        return _extract_text_from_docx(file_bytes)

    # если захотим – потом добавим .doc, .txt и т.д.
    raise ValueError("Поддерживаются только .pdf и .docx")


async def chunk_and_embed_file(file_bytes: bytes, filename: str, conn) -> int:
    """Читает файл → вытаскивает текст → режет на чанки → пишет эмбеддинги в БД."""
    text = extract_text_from_bytes(file_bytes, filename)
    if not text.strip():
        return 0

    return await chunk_and_embed_to_db(text, conn)



