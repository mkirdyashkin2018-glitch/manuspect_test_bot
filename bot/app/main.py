import asyncio, logging
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message
from aiogram.client.default import DefaultBotProperties

from .config import CFG
from .utils.logging import setup_logging
from .llm.graph import app, generate_answer_from_plaintext
from .llm.memory import init_memory, save_message
setup_logging(CFG.LOG_LEVEL)


async def main() -> None:
    # создаём таблицу
    await init_memory()  

    bot = Bot(
        token=CFG.TELEGRAM_BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()

    # Обработка всех текстовых сообщений (кроме сообщений от администратора)
    @dp.message(F.text & ~F.via_bot, flags={"block": True})
    async def handle_text(msg: Message) -> None:
        chat_id = str(msg.chat.id)
        user_name = msg.from_user.first_name or "Пользователь"
        chat_type = msg.chat.type
        
        logging.info(f"📨 Message received:")
        logging.info(f"   From: {user_name} (ID: {msg.from_user.id})")
        logging.info(f"   Chat: {chat_id} (Type: {chat_type})")
        logging.info(f"   Text: {msg.text[:100]}...")
        
        try:
            result = await app.ainvoke({
                "chat_id": chat_id, 
                "user_text": msg.text.strip(), 
                "answer": ""
            })
            
            await msg.answer(result["answer"])
            logging.info(f"✅ Response sent to {user_name} in {chat_type}")
            
        except Exception as e:
            logging.exception(f"❌ LLM error for {user_name}: {e}")
            await msg.answer("Извините, произошла ошибка при обработке вашего сообщения. Попробуйте ещё раз.")

    # Обработка business_message для Telegram Business (кроме сообщений от администратора)
    @dp.business_message(F.text & (F.from_user.id != CFG.ADMIN_ID), flags={"block": True})
    async def handle_business_text(msg: Message) -> None:
        chat_id = str(msg.chat.id)
        user_name = msg.from_user.first_name or "Пользователь"
        chat_type = msg.chat.type
        logging.info(f"📨 Business message from {user_name}: {msg.text[:100]}...")
        
        try:
            # Получаем ответ от OpenAI
            result = await app.ainvoke({
                "chat_id": chat_id, 
                "user_text": msg.text.strip(), 
                "answer": ""
            })
            
            # Отправляем ответ
            await msg.answer(result["answer"])
            
            logging.info(f"✅ Business response sent to {user_name}")
            
        except Exception as e:
            logging.exception(f"❌ Error processing business message from {user_name}: {e}")
            await msg.answer("Извините, произошла ошибка при обработке вашего сообщения. Попробуйте ещё раз.")

    # Обработка медиа-файлов (простое уведомление)
    @dp.message(F.photo | F.document | F.voice | F.audio | F.video, flags={"block": True})
    async def handle_media(msg: Message) -> None:
        chat_type = msg.chat.type
        logging.info(f"📎 Media message in {chat_type} chat {msg.chat.id}")
        await msg.answer("Я пока работаю только с текстовыми сообщениями. Пожалуйста, опишите вашу проблему текстом.")

    # Обработчик для всех остальных сообщений (для отладки)
    @dp.message(flags={"block": True})
    async def handle_any_message(msg: Message) -> None:
        chat_type = msg.chat.type
        logging.info(f"🔍 Any message in {chat_type} chat {msg.chat.id}")
        logging.info(f"   Message type: {type(msg).__name__}")
        logging.info(f"   Content type: {msg.content_type}")
        logging.info(f"   From: {msg.from_user.first_name if msg.from_user else 'Unknown'}")

    logging.info("Starting bot polling…")
    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("Bot stopped.")
