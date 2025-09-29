import asyncio, logging
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message
from aiogram.client.default import DefaultBotProperties

from .config import CFG
from .utils.logging import setup_logging
from .llm.graph import app, generate_answer_from_plaintext
from .llm.memory import init_memory, save_message
from .llm.prompts import IMAGE_PROMPT_PREFIX, AUDIO_PROMPT_PREFIX
from .media.image import download_image, ocr_image
from .media.audio import transcribe_voice

setup_logging(CFG.LOG_LEVEL)


async def main() -> None:
    # создаём таблицу
    await init_memory()  

    bot = Bot(
        token=CFG.TELEGRAM_BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()

    @dp.message(F.text == "/start", flags={"block": True})
    async def cmd_start(msg: Message) -> None:
        await msg.answer("Привет! Я помню контекст диалога в пределах окна модели. Пиши :)")

    # Текст -> граф с памятью
    @dp.message(F.text & ~F.via_bot, flags={"block": True})
    async def handle_text(msg: Message) -> None:
        chat_id = str(msg.chat.id)
        try:
            result = await app.ainvoke({"chat_id": chat_id, "user_text": msg.text.strip(), "answer": ""})
            await msg.answer(result["answer"])
        except Exception:
            logging.exception("LLM error (text)")
            await msg.answer("Не смог сгенерировать ответ. Попробуй ещё.")

    # Фото
    @dp.message(F.photo | (F.document & F.document.mime_type.startswith("image/")), flags={"block": True})
    async def handle_image(msg: Message) -> None:
        chat_id = str(msg.chat.id)
        try:
            file_id = msg.document.file_id if msg.document else msg.photo[-1].file_id
            img_path = await download_image(bot, file_id)
            ocr_text = ocr_image(img_path)

            caption = (msg.caption or "").strip()
            prompt = IMAGE_PROMPT_PREFIX.format(ocr=ocr_text or "(пусто)", caption=caption or "(нет)")

            # ответ с учётом истории
            answer = await generate_answer_from_plaintext(chat_id, prompt)
            await msg.answer(answer)
        except Exception:
            logging.exception("Image handling error")
            await msg.answer("Не получилось обработать изображение. Попробуй прислать как файл.")

    # Голос / Аудио
    @dp.message(F.voice | F.audio, flags={"block": True})
    async def handle_voice(msg: Message) -> None:
        chat_id = str(msg.chat.id)
        try:
            file_id = msg.voice.file_id if msg.voice else msg.audio.file_id
            transcript = await transcribe_voice(bot, file_id)
            if not transcript:
                await msg.answer("Не удалось распознать речь. Проверь FFmpeg/Whisper и попробуй ещё.")
                return

            prompt = AUDIO_PROMPT_PREFIX.format(transcript=transcript)
            answer = await generate_answer_from_plaintext(chat_id, prompt)
            await msg.answer(answer)
        except Exception:
            logging.exception("Audio handling error")
            await msg.answer("Не получилось обработать голос. Проверь FFmpeg и попробуй ещё.")

    logging.info("Starting bot polling…")
    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("Bot stopped.")
