import asyncio
import logging

from aiogram import F, Router
from aiogram.enums import ChatAction
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

from app.llm import LLMClient
from app.memory import ConversationMemory

logger = logging.getLogger(__name__)

WELCOME = (
    "Здравствуйте! Я — ассистент компании «Центр Красок».\n"
    "Спросите про наши краски, декоративные покрытия, колеровку, инструменты, "
    "доставку или вакансии — отвечу на основе данных компании.\n"
    "Команда /reset очищает контекст диалога."
)

OFF_TOPIC_HINT_LIMIT = 1500


def build_router(memory: ConversationMemory, llm: LLMClient) -> Router:
    router = Router(name="centr-krasok")

    @router.message(CommandStart())
    async def on_start(message: Message) -> None:
        await memory.reset(message.from_user.id)
        await message.answer(WELCOME)

    @router.message(Command("reset"))
    async def on_reset(message: Message) -> None:
        await memory.reset(message.from_user.id)
        await message.answer("Контекст диалога очищен. Задавайте новый вопрос.")

    @router.message(F.text)
    async def on_text(message: Message) -> None:
        user_id = message.from_user.id
        text = (message.text or "").strip()

        if not text:
            return
        if len(text) > OFF_TOPIC_HINT_LIMIT:
            await message.answer(
                f"Слишком длинное сообщение. Пожалуйста, до {OFF_TOPIC_HINT_LIMIT} символов."
            )
            return

        typing_task = asyncio.create_task(_keep_typing(message))
        try:
            history = await memory.history(user_id)
            answer = await llm.reply(history, text)
        except Exception:
            logger.exception("Unhandled error while generating reply for user_id=%s", user_id)
            answer = "Что-то пошло не так. Попробуйте, пожалуйста, ещё раз."
        finally:
            typing_task.cancel()

        await memory.append(user_id, "user", text)
        await memory.append(user_id, "assistant", answer)
        await message.answer(answer)

    @router.message()
    async def on_unsupported(message: Message) -> None:
        await message.answer(
            "Я понимаю только текстовые вопросы о компании «Центр Красок». "
            "Напишите ваш вопрос текстом."
        )

    return router


async def _keep_typing(message: Message) -> None:
    """Держим индикатор 'печатает...' каждые ~4.5с, пока ждём LLM."""
    try:
        while True:
            await message.bot.send_chat_action(message.chat.id, ChatAction.TYPING)
            await asyncio.sleep(4.5)
    except asyncio.CancelledError:
        pass
