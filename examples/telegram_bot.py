"""Telegram bridge example. Install: pip install -e '.[telegram]'"""
from __future__ import annotations

import asyncio
import logging
import os

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

from key import AirmoxConnection

logging.basicConfig(level=logging.INFO)
BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
connection = AirmoxConnection.from_environment()
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


@dp.message(CommandStart())
async def start(message: Message) -> None:
    try:
        result = connection.verify()
        model_name = result.get("model", "نموذجك")
        await message.answer(
            f"مرحباً بك. الاتصال يعمل والنموذج المرتبط هو: {model_name}.\nأرسل رسالتك للبدء."
        )
    except Exception as exc:
        logging.exception("Airmox verification failed")
        await message.answer("تعذر الاتصال بنموذج Airmox. راجع إعدادات المفتاح والخادم.")


@dp.message(Command("help"))
async def help_command(message: Message) -> None:
    await message.answer("أرسل رسالة نصية وسأمررها إلى نموذج Airmox المرتبط بهذا المفتاح.")


@dp.message(F.text)
async def handle_text(message: Message) -> None:
    if not message.text:
        return
    await bot.send_chat_action(message.chat.id, "typing")
    try:
        # The model is a byte-level starter model. Keep the first prompt concise.
        prompt = f"user: {message.text[:4000]}\nassistant:"
        answer = await asyncio.to_thread(connection.ask, prompt, max_tokens=160)
        await message.answer(answer[:4000] or "لم ينتج النموذج نصاً هذه المرة.")
    except Exception:
        logging.exception("Airmox completion failed")
        await message.answer("حدث خطأ أثناء طلب الرد من النموذج. راجع سجل الخادم.")


async def main() -> None:
    try:
        await asyncio.to_thread(connection.verify)
    except Exception as exc:
        raise RuntimeError("Airmox key verification failed before bot startup") from exc
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
