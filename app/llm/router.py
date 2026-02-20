from fastapi import APIRouter, Depends
from db.deps import conn_to_db, save_message_and_trim, get_last_messages, 
from llm.deps import get_top_k_chunks
from llm.deps import llm
from db.schemas import TextIn
from tg.deps import get_user_from_telegram

router_llm = APIRouter(prefix="/llm", tags=["LLM"])

@router_llm.post("/ask")
def ask_llm(payload: TextIn, conn = Depends(conn_to_db)):

    user = payload.user
    question = payload.text

    save_message_and_trim(conn, user, "user", question)

    history = get_last_messages(conn, user, limit=10)

    history_text = "\n".join(
        f"{msg.role}: {msg.content}" for msg in history
    )

    chunks = get_top_k_chunks(question, conn, k=5)

    if not chunks:
        return {
            "answer": "В базе пока нет данных для ответа.",
            "context_used": [],
        }

    context = "\n\n---\n\n".join(chunks)

    prompt = f"""
    История диалога:
    {history_text}

    Контекст:
    {context}

    Вопрос: {question}
    """

    response = llm.invoke(prompt)
    answer = response.content if hasattr(response, "content") else str(response)

    save_message_and_trim(conn, user, "assistant", answer)

    return {
        "answer": answer
    }