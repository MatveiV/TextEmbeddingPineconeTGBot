"""
Telegram-бот с долгосрочной памятью на Pinecone.

Логика:
1. Каждое сообщение пользователя сохраняется в Pinecone как вектор (память).
2. Перед ответом бот делает query_vector — достаёт топ-5 похожих воспоминаний.
3. Воспоминания подставляются в системный промпт к GPT → бот отвечает с контекстом.

Команды:
  /start       — приветствие
  /memory      — показать статистику памяти
  /forget      — очистить всю память
  /save <текст> — сохранить воспоминание вручную
"""

from __future__ import annotations

import logging
import os
import uuid

import telebot
from dotenv import load_dotenv
from openai import OpenAI

from pine import PineconeVectorClient

load_dotenv()

# ---------------------------------------------------------------------------
# Логирование
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Ключевые слова для автосохранения воспоминаний
# ---------------------------------------------------------------------------
AUTO_SAVE_KEYWORDS = [
    "запомни", "важно", "мой", "моя", "моё", "мои",
    "люблю", "нравится", "предпочитаю", "хочу", "меня зовут",
    "я живу", "я работаю", "я учусь",
]

# ---------------------------------------------------------------------------
# Клиенты
# ---------------------------------------------------------------------------
bot = telebot.TeleBot(os.getenv("TELEGRAM_BOT_TOKEN", ""))

openai_client = OpenAI(
    base_url="https://api.proxyapi.ru/openai/v1",
    api_key=os.getenv("PROXY_API_KEY") or os.getenv("OPENAI_KEY"),
)

pine_client = PineconeVectorClient(
    api_key=os.getenv("PINECONE_API_KEY", ""),
    index_name=os.getenv("PINECONE_INDEX_NAME", "bot-memory"),
    dimension=1536,
    metric="cosine",
    cloud=os.getenv("PINECONE_CLOUD", "aws"),
    region=os.getenv("PINECONE_REGION", "us-east-1"),
)

MEMORY_NAMESPACE = "memories"

# ---------------------------------------------------------------------------
# Вспомогательные функции
# ---------------------------------------------------------------------------

def get_embedding(text: str) -> list[float]:
    """Возвращает эмбеддинг текста через модель из EMBEDDING_MODEL."""
    response = openai_client.embeddings.create(
        input=text,
        model=os.getenv("EMBEDDING_MODEL", "text-embedding-3-small"),
    )
    return response.data[0].embedding


def save_memory(text: str, user_id: int, memory_type: str = "auto") -> None:
    """Сохраняет текст как вектор в Pinecone с метаданными."""
    vector_id = f"{memory_type}_{uuid.uuid4()}"
    pine_client.upsert_vectors(
        vectors=[{
            "id": vector_id,
            "values": get_embedding(text),
            "metadata": {
                "content": text,
                "user_id": str(user_id),
                "type": memory_type,
            },
        }],
        namespace=MEMORY_NAMESPACE,
    )
    logger.info("Saved memory [%s] for user %s: %.60s...", memory_type, user_id, text)


def get_relevant_memories(query: str, user_id: int, top_k: int = 5) -> list[dict]:
    """Возвращает топ-K совпадений из Pinecone, отфильтрованных по user_id."""
    result = pine_client.query_vector(
        vector=get_embedding(query),
        top_k=top_k,
        filter_dict={"user_id": {"$eq": str(user_id)}},
        namespace=MEMORY_NAMESPACE,
    )
    matches = result.get("matches", [])
    logger.info(
        "Found %d relevant memories for user %s, query: %.60s...",
        len(matches), user_id, query,
    )
    return matches


def should_auto_save(text: str) -> bool:
    """Эвристика: сохранять ли сообщение автоматически по ключевым словам."""
    lower = text.lower()
    return any(kw in lower for kw in AUTO_SAVE_KEYWORDS)


def build_context(memories: list[dict]) -> str:
    """Формирует текстовый блок контекста из списка совпадений Pinecone."""
    if not memories:
        return "Релевантных воспоминаний не найдено."

    context = ""
    for i, memory in enumerate(memories[:5], 1):
        # Pinecone возвращает: {"id": ..., "score": ..., "metadata": {"content": ..., ...}}
        content = memory.get("metadata", {}).get("content", "")
        score = memory.get("score", 0.0)
        if content:
            context += f"{i}. {content} (релевантность: {score:.2f})\n"
    return context.strip() or "Релевантных воспоминаний не найдено."


def ask_gpt(user_message: str, memories: list[dict]) -> str:
    """Отправляет запрос в GPT с воспоминаниями в системном промпте."""
    context = build_context(memories)

    system_prompt = (
        "Ты умный помощник с долгосрочной памятью. "
        "Используй релевантные воспоминания из прошлых разговоров при формировании ответа. "
        "Если воспоминания содержат ответ на вопрос — обязательно используй их.\n\n"
        f"Релевантные воспоминания:\n{context}"
    )

    response = openai_client.chat.completions.create(
        model=os.getenv("CHAT_MODEL", "gpt-4o-mini"),
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        max_completion_tokens=1500,
    )
    return response.choices[0].message.content


# ---------------------------------------------------------------------------
# Обработчики команд
# ---------------------------------------------------------------------------

@bot.message_handler(commands=["start"])
def handle_start(message: telebot.types.Message) -> None:
    bot.reply_to(
        message,
        "Привет! Я бот с памятью 🧠\n"
        "Рассказывай мне что угодно — я запомню важное и буду учитывать это в ответах.\n\n"
        "/save <текст> — сохранить воспоминание вручную\n"
        "/memory — статистика памяти\n"
        "/forget — очистить всю память",
    )


@bot.message_handler(commands=["save"])
def handle_save(message: telebot.types.Message) -> None:
    """Ручное сохранение воспоминания командой /save <текст>."""
    text = message.text.replace("/save", "", 1).strip()
    if not text:
        bot.reply_to(message, "Укажи текст после команды: /save <текст>")
        return
    save_memory(text, user_id=message.from_user.id, memory_type="manual")
    bot.reply_to(message, f"Запомнил ✅\n_{text}_", parse_mode="Markdown")


@bot.message_handler(commands=["memory"])
def handle_memory(message: telebot.types.Message) -> None:
    stats = pine_client.describe_index_stats()
    namespaces = stats.get("namespaces", {})
    ns = namespaces.get(MEMORY_NAMESPACE, {})
    count = ns.get("vector_count", 0)
    bot.reply_to(message, f"В памяти хранится {count} воспоминаний.")


@bot.message_handler(commands=["forget"])
def handle_forget(message: telebot.types.Message) -> None:
    pine_client.delete_all_vectors(namespace=MEMORY_NAMESPACE)
    bot.reply_to(message, "Память очищена 🗑️")


# ---------------------------------------------------------------------------
# Основной обработчик сообщений
# ---------------------------------------------------------------------------

@bot.message_handler(func=lambda m: True)
def handle_message(message: telebot.types.Message) -> None:
    user_text = message.text or ""
    if not user_text.strip():
        return

    user_id = message.from_user.id

    # 1. Получаем топ-5 релевантных воспоминаний из Pinecone только этого пользователя
    relevant_memories = get_relevant_memories(user_text, user_id=user_id, top_k=5)

    # 2. Автосохранение по ключевым словам
    if should_auto_save(user_text):
        save_memory(user_text, user_id=user_id, memory_type="auto")

    # 3. Генерируем ответ с контекстом воспоминаний
    answer = ask_gpt(user_text, relevant_memories)

    bot.reply_to(message, answer)


# ---------------------------------------------------------------------------
# Запуск
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    logger.info("Bot started. Listening...")
    bot.infinity_polling()
