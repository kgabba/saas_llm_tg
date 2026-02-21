from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncConnection
from db.deps import (
    conn_to_db,
    save_message_and_trim,
    get_last_messages,
    get_user_state,
    set_user_state,
    create_order,
    get_db_conn
)
from llm.deps import get_top_k_chunks, llm
from db.schemas import TextIn

router_llm = APIRouter(prefix="/llm", tags=["LLM"])


    # ← новая зависимость

@router_llm.post("/ask")
async def ask_llm(payload: TextIn, conn: AsyncConnection = Depends(get_db_conn)):

    user = payload.user
    question = payload.text.strip()

    await save_message_and_trim(conn, user, "user", question)
    history = await get_last_messages(conn, user, limit=20)
    history_text = "\n".join(history)

    # 3️⃣ получаем состояние пользователя
    state = await get_user_state(conn, user)
    lower_q = question.lower()

    # 4️⃣ если пользователь выразил намерение купить
    if state == "browsing" and any(word in lower_q for word in ["купить", "заказать", "оформить"]):
        await set_user_state(conn, user, "ordering")
        state = "ordering"

    # 5️⃣ если пользователь уже в процессе заказа и ввёл телефон
    if state == "ordering" and any(char.isdigit() for char in question) and len(question) >= 10:
        await create_order(conn, user, history_text)
        await set_user_state(conn, user, "browsing")

        answer = "Спасибо! Ваша заявка принята. Наш менеджер свяжется с вами в ближайшее время."
        await save_message_and_trim(conn, user, "assistant", answer)
        return {"answer": answer}

    # 6️⃣ получаем контекст
    chunks = await get_top_k_chunks(question, conn, k=5)
    context = "\n\n---\n\n".join(chunks) if chunks else ""

    # 7️⃣ формируем системную инструкцию
    if state == "browsing":
        system_instruction = (
            "Ты ассистент интернет-магазина.\n\n"
            "Твоя задача:\n"
            "- консультировать по ассортименту\n"
            "- отвечать дружелюбно и профессионально\n"
            "- НЕ предлагать оформление заявки,\n"
            "  пока пользователь прямо не скажет, что хочет купить"
        )
    elif state == "ordering":
        system_instruction = (
            "Пользователь хочет оформить заказ.\n\n"
            "Твоя задача:\n"
            "- уточнить параметры товара\n"
            "- затем попросить имя\n"
            "- затем попросить номер телефона\n"
            "- задавай вопросы пошагово\n"
            "- не переходи к следующему шагу,\n"
            "  пока не получишь ответ"
        )

    # 8️⃣ собираем финальный prompt
    prompt = (
        f"{system_instruction}\n\n"
        f"История диалога:\n{history_text}\n\n"
        f"Контекст:\n{context}\n\n"
        f"Вопрос пользователя:\n{question}"
    )

    # 9️⃣ вызываем LLM
    # синхронный вызов ChatOpenAI.invoke
    try:
        response = llm.invoke(prompt)
        answer = getattr(response, "content", str(response))
    except Exception as e:
        answer = f"Ошибка при обработке запроса: {e}"

    # 🔟 сохраняем ответ ассистента
    await save_message_and_trim(conn, user, "assistant", answer)

    return {"answer": answer}