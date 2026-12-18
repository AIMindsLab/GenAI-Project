import asyncio
import logging
from os import getenv
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import Message
from chatllm import ChatAI

# Initialize the ChatAI instance
load_dotenv()

chat_ai_instance = ChatAI(model_name="gpt-5.5")
dp = Dispatcher()


@dp.message(CommandStart())
async def start(message: Message) -> None:
    logging.info(f"Received /start command from {message.from_user.full_name}")
    await message.answer(f"Hello, {message.from_user.full_name}!")


@dp.message()
async def echo(message: Message) -> None:
    try:
        logging.info(f"Echoing message from {message.from_user.full_name}: {message.text}")
       # await message.send_copy(chat_id=message.chat.id)
        await message.answer(chat_ai_instance.generate_response(message.text, chat_id=message.chat.id))
    except TypeError:
        await message.answer("Nice try!")


async def main() -> None:
    bot = Bot(token=getenv("TELEGRAM_TOKEN"))
    await dp.start_polling(bot)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())