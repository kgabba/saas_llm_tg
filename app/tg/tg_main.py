import os
import io
import asyncio
import aiohttp
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message
from aiogram.filters import CommandStart

BOT_TOKEN = os.getenv("BOT_TOKEN")
BASE_API_URL = os.getenv("API_BASE_URL")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

@dp.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer(
        "Здравствуйте! Напишите ваш вопрос 😊"
    )

@dp.message()
async def handle_message(message: Message):

    user_id = str(message.from_user.id)
    text = message.text

    async with aiohttp.ClientSession() as session:
        async with session.post(
            f"{BASE_API_URL}/llm/ask",
            json={
                "user": user_id,
                "text": text
            }
        ) as resp:

            data = await resp.json()
            answer = data.get("answer", "Ошибка ответа сервера")

    await message.answer(answer)


async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())