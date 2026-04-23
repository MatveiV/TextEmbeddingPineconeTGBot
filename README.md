# Telegram-бот с векторной памятью на Pinecone

Бот запоминает информацию из разговоров, сохраняет её как векторные эмбеддинги в Pinecone и использует семантический поиск для формирования контекстных ответов через GPT.

---

## Структура проекта

```
├── bot.py            — Telegram-бот с памятью
├── pine.py           — клиент Pinecone (PineconeVectorClient)
├── test.py           — загрузка тестовых данных и демо поиска
├── requirements.txt  — зависимости
└── .env              — переменные окружения
```

---

## C4 — Уровень 1: Контекст системы

```mermaid
C4Context
    title Контекст системы — Telegram-бот с памятью

    Person(user, "Пользователь", "Общается с ботом через Telegram")

    System(bot_system, "Бот с памятью", "Telegram-бот, который запоминает информацию и отвечает с учётом контекста")

    System_Ext(telegram, "Telegram API", "Доставка сообщений между пользователем и ботом")
    System_Ext(openai, "OpenAI / ProxyAPI", "Генерация эмбеддингов и текстовых ответов (GPT)")
    System_Ext(pinecone, "Pinecone", "Векторная база данных для хранения и поиска воспоминаний")

    Rel(user, telegram, "Отправляет сообщения")
    Rel(telegram, bot_system, "Передаёт сообщения через webhook / polling")
    Rel(bot_system, openai, "Запрашивает эмбеддинги и генерацию ответов")
    Rel(bot_system, pinecone, "Сохраняет и ищет векторы памяти")
    Rel(bot_system, telegram, "Отправляет ответы пользователю")
```

---

## C4 — Уровень 2: Контейнеры

```mermaid
C4Container
    title Контейнеры системы

    Person(user, "Пользователь")

    System_Ext(telegram, "Telegram API")
    System_Ext(openai, "OpenAI / ProxyAPI")
    System_Ext(pinecone, "Pinecone Vector DB")

    System_Boundary(app, "Бот с памятью") {
        Container(bot_py, "bot.py", "Python / pyTelegramBotAPI", "Обработка команд, управление памятью, генерация ответов")
        Container(pine_py, "pine.py", "Python / pinecone-client", "Абстракция над Pinecone SDK: upsert, query, fetch, delete")
        Container(test_py, "test.py", "Python", "Загрузка тестовых данных, демо семантического поиска")
        ContainerDb(env, ".env", "Конфигурация", "API-ключи, модели, параметры индекса")
    }

    Rel(user, telegram, "Сообщения")
    Rel(telegram, bot_py, "Updates (polling)")
    Rel(bot_py, pine_py, "upsert_vectors / query_vector")
    Rel(bot_py, openai, "embeddings.create / chat.completions.create")
    Rel(pine_py, pinecone, "Pinecone SDK REST API")
    Rel(bot_py, env, "os.getenv()")
    Rel(test_py, pine_py, "upsert_vectors / query_vector")
    Rel(test_py, openai, "embeddings.create")
```

---

## C4 — Уровень 3: Компоненты bot.py

```mermaid
C4Component
    title Компоненты bot.py

    System_Ext(telegram, "Telegram API")
    System_Ext(openai, "OpenAI / ProxyAPI")

    Container_Boundary(bot_py, "bot.py") {
        Component(handlers, "Message Handlers", "pyTelegramBotAPI", "handle_message, handle_start, handle_save, handle_memory, handle_forget")
        Component(memory_ops, "Memory Operations", "Python functions", "save_memory, get_relevant_memories, should_auto_save")
        Component(context_builder, "Context Builder", "Python functions", "build_context — формирует текст из векторов Pinecone")
        Component(gpt, "GPT Caller", "Python functions", "ask_gpt — системный промпт + воспоминания + запрос пользователя")
        Component(embedder, "Embedder", "Python functions", "get_embedding — текст → вектор float[1536]")
    }

    Container(pine_py, "pine.py", "PineconeVectorClient")

    Rel(telegram, handlers, "Входящие сообщения")
    Rel(handlers, memory_ops, "Вызов при каждом сообщении")
    Rel(handlers, gpt, "Передача текста и воспоминаний")
    Rel(memory_ops, embedder, "Получение вектора для сохранения/поиска")
    Rel(memory_ops, pine_py, "upsert_vectors / query_vector")
    Rel(gpt, context_builder, "Формирование контекста из matches")
    Rel(gpt, openai, "chat.completions.create")
    Rel(embedder, openai, "embeddings.create")
```

---

## Sequence — Обработка входящего сообщения

```mermaid
sequenceDiagram
    actor User as Пользователь
    participant TG as Telegram API
    participant Bot as bot.py
    participant OAI as OpenAI / ProxyAPI
    participant Pine as pine.py
    participant DB as Pinecone

    User->>TG: Отправляет сообщение
    TG->>Bot: handle_message(message)

    Bot->>OAI: embeddings.create(text)
    OAI-->>Bot: vector[1536]

    Bot->>Pine: query_vector(vector, top_k=5)
    Pine->>DB: POST /query
    DB-->>Pine: matches[{id, score, metadata}]
    Pine-->>Bot: top-5 воспоминаний

    alt Сообщение содержит ключевые слова
        Bot->>OAI: embeddings.create(text)
        OAI-->>Bot: vector[1536]
        Bot->>Pine: upsert_vectors([{id, values, metadata}])
        Pine->>DB: POST /vectors/upsert
        DB-->>Pine: {upserted_count: 1}
    end

    Bot->>Bot: build_context(memories)
    Bot->>OAI: chat.completions.create(system+context, user)
    OAI-->>Bot: answer text

    Bot->>TG: reply_to(message, answer)
    TG->>User: Ответ бота
```

---

## Sequence — Ручное сохранение /save

```mermaid
sequenceDiagram
    actor User as Пользователь
    participant TG as Telegram API
    participant Bot as bot.py
    participant OAI as OpenAI / ProxyAPI
    participant Pine as pine.py
    participant DB as Pinecone

    User->>TG: /save Мне нравится жёлтый VW Beetle
    TG->>Bot: handle_save(message)
    Bot->>OAI: embeddings.create(text)
    OAI-->>Bot: vector[1536]
    Bot->>Pine: upsert_vectors([{id:"manual_uuid", values, metadata:{type:"manual"}}])
    Pine->>DB: POST /vectors/upsert
    DB-->>Pine: {upserted_count: 1}
    Bot->>TG: "Запомнил ✅"
    TG->>User: Подтверждение
```

---

## Class — PineconeVectorClient (pine.py)

```mermaid
classDiagram
    class PineconeVectorClient {
        +str index_name
        -Pinecone pc
        -Index index

        +__init__(api_key, index_name, dimension, metric, cloud, region)
        +upsert_vectors(vectors, namespace) Dict
        +fetch_vector(vector_id, namespace) Dict
        +query_vector(vector, top_k, filter_dict, namespace) Dict
        +delete_vector(vector_id, namespace) Dict
        +delete_all_vectors(namespace) Dict
        +describe_index_stats() Dict
        +list_indexes() List
        +delete_index() None
    }

    class BotMemoryLayer {
        +get_embedding(text) list~float~
        +save_memory(text, user_id, memory_type) None
        +get_relevant_memories(query, top_k) list~dict~
        +should_auto_save(text) bool
        +build_context(memories) str
        +ask_gpt(user_message, memories) str
    }

    class TelegramHandlers {
        +handle_start(message)
        +handle_save(message)
        +handle_memory(message)
        +handle_forget(message)
        +handle_message(message)
    }

    TelegramHandlers --> BotMemoryLayer : вызывает
    BotMemoryLayer --> PineconeVectorClient : upsert / query
```

---

## Flowchart — Логика автосохранения

```mermaid
flowchart TD
    A([Входящее сообщение]) --> B[get_relevant_memories\ntop-5 из Pinecone]
    B --> C{should_auto_save?\nключевые слова}
    C -- Да --> D[save_memory\ntype=auto]
    C -- Нет --> E[Пропустить сохранение]
    D --> F[build_context\nиз matches]
    E --> F
    F --> G[ask_gpt\nsystem prompt + context + user]
    G --> H[Ответ пользователю]
```

---

## Переменные окружения

| Переменная | Описание | Пример |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | Токен бота от @BotFather | `123456:ABC...` |
| `PINECONE_API_KEY` | API-ключ Pinecone | `pcsk_...` |
| `PINECONE_INDEX_NAME` | Имя индекса для воспоминаний | `textembedingmv` |
| `PINECONE_CLOUD` | Облако Pinecone Serverless | `aws` |
| `PINECONE_REGION` | Регион Pinecone | `us-east-1` |
| `PROXY_API_KEY` | Ключ ProxyAPI для OpenAI | `sk-...` |
| `EMBEDDING_MODEL` | Модель эмбеддингов | `text-embedding-3-small` |
| `CHAT_MODEL` | Модель генерации ответов | `gpt-4o-mini` |

---

## Скриншоты

Индекс `test-index` в Pinecone после загрузки тестовых данных:
![TestIndex at Pinecone](Screenshots/TestIndex%20at%20Pinecone.png)

Индекс `textembedingmv` с эмбеддингами фраз:
![TextEmbeddingMV Index](Screenshots/TextEmbeddingMV%20Index%20at%20Pinecone.png)

Запись вектора в индексе `textembedingmv`:
![Record in TextEmbedingMV](Screenshots/Record%20in%20TextEmbedingMV%20Index%20at%20Pinecone.png)

Логи бота при обработке запросов:
![Logging](Screenshots/Logging.png)

Логи с найденными воспоминаниями:
![Logging Memory](Screenshots/LoggingMemory.png)

Записи в памяти бота:
![Memory Records](Screenshots/MemoryRecords.png)

Ручное сохранение воспоминания командой `/save`:
![Save in memory](Screenshots/Save%20in%20memory.png)

Бот запомнил предпочтение цвета автомобиля:
![Запоминание и вопрос о цвете](Screenshots/Запоминание%20и%20вопрос%20о%20цвете.png)

Ответ из памяти на вопрос о цвете машины:
![Вопрос из памяти](Screenshots/Вопрос%20из%20памяти.png)

---

## Быстрый старт

```bash
# 1. Установить зависимости
pip install -r requirements.txt

# 2. Заполнить .env (токен бота и API-ключи)

# 3. Загрузить тестовые данные в Pinecone (опционально)
python test.py

# 4. Запустить бота
python bot.py
```

---

## Команды бота

| Команда | Описание |
|---|---|
| `/start` | Приветствие и справка |
| `/save <текст>` | Сохранить воспоминание вручную |
| `/memory` | Количество воспоминаний в базе |
| `/forget` | Очистить всю память |
