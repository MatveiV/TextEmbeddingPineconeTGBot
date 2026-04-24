from openai import OpenAI
from dotenv import load_dotenv
import os

from pine import PineconeVectorClient

load_dotenv()

# ---------------------------------------------------------------------------
# Базовый тест эмбеддинга (закомментирован, оставлен для справки).
# client = OpenAI(
#     base_url="https://api.proxyapi.ru/openai/v1",
#     api_key=os.getenv("PROXY_API_KEY"),
# )
# response = client.embeddings.create(
#     input="Пицца Пепперони",
#     model="text-embedding-3-small",
# )
# embedding = response.data[0].embedding
# print(embedding)
# print(len(embedding))
# ---------------------------------------------------------------------------

# Шаблон вектора (структура для загрузки в Pinecone).
# {
#     "id": "vector-1",
#     "values": [0.1, 0.2, 0.3] + [0.0] * 1533,
#     "metadata": {"text": "Пример текста 1", "category": "test"}
# }

# ---------------------------------------------------------------------------
# 100 фактов: 50 про Nissan Juke, 50 про Volkswagen Beetle
# ---------------------------------------------------------------------------
FACTS = [
    # --- Nissan Juke (1–50) ---
    "Nissan Juke впервые представили в 2010 году как компактный городской кроссовер.",
    "Первое поколение Nissan Juke построено на платформе Nissan B.",
    "Дизайн Nissan Juke сделал ставку на необычную форму фар и арок.",
    "У Nissan Juke высокая посадка водителя, удобная для города.",
    "В линейке Nissan Juke были версии с передним и полным приводом.",
    "Nissan Juke Nismo получил спортивные настройки подвески и кузова.",
    "Версия Juke Nismo RS имела более мощный турбомотор 218 л.с.",
    "В салоне Nissan Juke применялась яркая центральная консоль в стиле мото-бака.",
    "Клиренс Nissan Juke составляет около 170 мм, что удобно для города.",
    "Nissan Juke часто выбирают как второй автомобиль в семье.",
    "У Nissan Juke компактная длина около 4,1 м, удобная для парковки.",
    "Модель Nissan Juke популярна благодаря выразительному экстерьеру.",
    "На ряде рынков Nissan Juke оснащался турбомотором 1.6 DIG-T 190 л.с.",
    "Nissan Juke предлагал вариатор Xtronic в массовых комплектациях.",
    "В ранних версиях Nissan Juke были атмосферные бензиновые двигатели 1.6.",
    "Juke отличался широким выбором контрастных двухцветных окрасок кузова.",
    "Инженеры Nissan сделали акцент на маневренности Juke в городских условиях.",
    "Передние ручки задних дверей у Nissan Juke замаскированы в стойках кузова.",
    "Второе поколение Nissan Juke вышло в 2019 году с обновлённым дизайном.",
    "Новый Nissan Juke стал просторнее в зоне коленей задних пассажиров.",
    "Во втором поколении Nissan Juke улучшили качество материалов интерьера.",
    "Nissan Juke второго поколения получил современную мультимедиа-систему с 8-дюймовым экраном.",
    "Для Nissan Juke доступны системы удержания в полосе и экстренного торможения.",
    "У Nissan Juke часто отмечают бодрую управляемость на загородных дорогах.",
    "Багажник Nissan Juke вырос с 251 до 354 л во втором поколении.",
    "Nissan Juke использует платформу CMF-B в новом поколении.",
    "В Европе Nissan Juke часто комплектуется трёхцилиндровым турбомотором 1.0 DIG-T.",
    "Некоторые версии Nissan Juke имеют пресеты выбора режимов езды: Normal, Sport, Eco.",
    "Nissan Juke сочетает элементы купе и кроссовера в силуэте кузова.",
    "Для Nissan Juke предлагаются пакеты персонализации салона и экстерьера.",
    "Камеры кругового обзора и парктроники помогают Juke в тесных дворах.",
    "Nissan Juke ориентирован на молодых водителей и городскую аудиторию.",
    "Модель Juke стала одной из икон сегмента B-SUV в Европе.",
    "В подвеске Nissan Juke используется настройка на баланс комфорта и отклика.",
    "Nissan Juke экономичен при спокойной городской езде — около 6–7 л/100 км.",
    "У Nissan Juke характерная линия остекления задней части кузова.",
    "В ряде стран Nissan Juke предлагался с шестиступенчатой механической коробкой.",
    "Juke в версии Tekna обычно включает расширенный набор опций безопасности.",
    "Nissan Juke поддерживает интеграцию смартфона через Apple CarPlay и Android Auto.",
    "Шумоизоляцию во втором поколении Nissan Juke заметно улучшили.",
    "Nissan Juke выделяется крупной V-образной решёткой радиатора V-Motion.",
    "У Juke хорошие углы обзора вперёд благодаря высокой посадке водителя.",
    "Nissan Juke часто выбирают за узнаваемый и смелый дизайн среди конкурентов.",
    "На вторичном рынке Nissan Juke ценят за ликвидность в крупных городах.",
    "Nissan Juke имеет короткие свесы, полезные при въезде на бордюры.",
    "В некоторых комплектациях Juke доступны адаптивные светодиодные фары.",
    "Nissan Juke получил пять звёзд Euro NCAP в тесте безопасности 2019 года.",
    "Управление климатом в Juke удобно расположено под мультимедиа-блоком.",
    "Nissan Juke сочетает практичность кроссовера и компактность хэтчбека.",
    "Модель Nissan Juke стала важной частью глобальной линейки Nissan.",
    # --- Volkswagen Beetle (51–100) ---
    "Volkswagen Beetle известен во всём мире как классический Жук.",
    "История Volkswagen Beetle начинается в конце 1930-х годов в Германии.",
    "После Второй мировой войны Volkswagen Beetle стал символом доступной мобильности.",
    "Классический Жук имел заднемоторную компоновку и воздушное охлаждение двигателя.",
    "Оппозитный двигатель Volkswagen Beetle отличался простой и надёжной конструкцией.",
    "Ранние Beetle имели минималистичный интерьер и простое техническое обслуживание.",
    "Volkswagen Beetle стал одним из самых массовых автомобилей в истории — более 21 млн экземпляров.",
    "Производство классического Жука продолжалось десятилетиями в разных странах мира.",
    "У классического Beetle узнаваемая округлая форма кузова с плавными линиями.",
    "Передний багажник у Beetle расположен под капотом спереди, двигатель — сзади.",
    "Запасное колесо у классических Beetle часто лежало в переднем багажном отсеке.",
    "В 1960-х годах Volkswagen Beetle стал частью поп-культуры и символом свободы.",
    "Фильм о Херби сделал Volkswagen Beetle ещё более популярным в массовой культуре.",
    "Классический Жук славился ремонтопригодностью и простотой механики.",
    "В ряде регионов Beetle ценили за надёжность на плохих дорогах и в сложных условиях.",
    "У классического Beetle был характерный звук оппозитного мотора с воздушным охлаждением.",
    "Салон классического Жука рассчитан на базовый комфорт без излишеств.",
    "Многие владельцы Beetle занимались тюнингом и кастомизацией своих автомобилей.",
    "В Мексике классический Volkswagen Beetle выпускали вплоть до 2003 года.",
    "Новый Volkswagen New Beetle представили в конце 1990-х годов на автосалоне в Детройте.",
    "New Beetle получил переднемоторную компоновку и водяное охлаждение двигателя.",
    "Платформа New Beetle была унифицирована с Volkswagen Golf четвёртого поколения.",
    "Дизайн New Beetle отсылал к классическому Жуку, сохраняя округлые формы.",
    "В салоне New Beetle на торпедо часто устанавливали фирменную вазу для живого цветка.",
    "Volkswagen Beetle второго современного поколения вышел в 2011 году.",
    "Новый Beetle 2011 года стал визуально более широким и приземистым по сравнению с предшественником.",
    "Для современного Beetle предлагались бензиновые и дизельные моторы разной мощности.",
    "Существовали версии Beetle с роботизированной коробкой передач DSG.",
    "Кабриолет Volkswagen Beetle пользовался спросом в тёплых странах и среди любителей открытых машин.",
    "Beetle всегда выделялся дружелюбным ретро-дизайном, привлекающим широкую аудиторию.",
    "Внутри современного Beetle использовались элементы интерьера от других моделей VW.",
    "Системы безопасности в новых Beetle соответствовали современным стандартам Euro NCAP.",
    "Volkswagen выпускал специальные серии Beetle с уникальным декором и цветовыми решениями.",
    "Классический Жук часто участвовал в любительском автоспорте и ралли.",
    "Для Beetle существовал большой рынок запчастей и аксессуаров по всему миру.",
    "Подвеска классического Жука проста и хорошо изучена энтузиастами и механиками.",
    "Расход топлива у поздних версий Beetle был конкурентным для своего класса и времени.",
    "Многие клубы владельцев Beetle проводят фестивали, встречи и выставки.",
    "Volkswagen Beetle считается иконой автомобильного дизайна XX века.",
    "Форма кузова Beetle обеспечивала низкое аэродинамическое сопротивление для своей эпохи.",
    "В классическом Beetle двигатель находился за задней осью, что влияло на развесовку.",
    "Управляемость классического Жука имеет особый характер из-за заднемоторной компоновки.",
    "Восстановленные Beetle ценятся коллекционерами и любителями ретроавтомобилей по всему миру.",
    "Современный Beetle предлагал мультимедиа-систему с Bluetooth-подключением и навигацией.",
    "Beetle с турбомотором 1.4 TSI мог быть довольно динамичным в городских условиях.",
    "В 2019 году Volkswagen официально завершил производство модели Beetle.",
    "Несмотря на завершение выпуска, интерес к Beetle среди поклонников остаётся высоким.",
    "Классический Жук часто используют в рекламных кампаниях и кинопроектах.",
    "Volkswagen Beetle ассоциируется с простотой, надёжностью и неповторимым стилем.",
    "История Beetle демонстрирует, как один дизайн может пережить несколько поколений покупателей.",
]

# ---------------------------------------------------------------------------
# OpenAI клиент для получения эмбеддингов через ProxyAPI
# ---------------------------------------------------------------------------
client = OpenAI(
    base_url="https://api.proxyapi.ru/openai/v1",
    api_key=os.getenv("PROXY_API_KEY") or os.getenv("OPENAI_KEY"),
)


def get_embedding(text: str) -> list[float]:
    """Возвращает векторное представление текста через text-embedding-3-small."""
    response = client.embeddings.create(
        input=text,
        model="text-embedding-3-small",
    )
    return response.data[0].embedding


def upload_facts_to_index() -> None:
    """Проходит по каждой фразе из FACTS, создаёт эмбеддинг и загружает
    вектор в индекс 'textembeddingmv' через PineconeVectorClient."""

    pinecone_key = os.getenv("PINECONE_API_KEY")
    if not pinecone_key:
        raise ValueError("PINECONE_API_KEY is empty. Fill it in .env file.")

    # Создаём клиент из нашего модуля pine.py, а не напрямую через Pinecone SDK
    pine_client = PineconeVectorClient(
        api_key=pinecone_key,
        index_name="textembeddingmv",
        dimension=1536,
        metric="cosine",
        cloud=os.getenv("PINECONE_CLOUD", "aws"),
        region=os.getenv("PINECONE_REGION", "us-east-1"),
    )

    print(f"Uploading {len(FACTS)} vectors to index 'textembeddingmv'...\n")

    for idx, text in enumerate(FACTS, start=1):
        vector = {
            "id": str(idx),           # ID = порядковый номер фразы
            "values": get_embedding(text),
            "metadata": {"text": text},
        }
        result = pine_client.upsert_vectors(vectors=[vector])
        print(f"[{idx:>3}/100] upserted → {result}")

    print("\nDone. Index stats:")
    print(pine_client.describe_index_stats())


def build_vectors() -> list[dict]:
    """Формирует список векторов из FACTS с метаданными для загрузки в Pinecone."""
    vectors = []
    for idx, text in enumerate(FACTS, start=1):
        category = "nissan_juke" if idx <= 50 else "volkswagen_beetle"
        embedding = get_embedding(text)
        vectors.append(
            {
                "id": f"vector-{idx}",
                "values": embedding,
                "metadata": {
                    "text": text,
                    "category": category,
                    "source": "test_facts",
                },
            }
        )
        print(f"Prepared vector {idx}/100")
    return vectors


def main() -> None:
    pinecone_key = os.getenv("PINECONE_API_KEY")
    if not pinecone_key:
        raise ValueError("PINECONE_API_KEY is empty. Fill it in .env file.")

    index_name = os.getenv("PINECONE_INDEX_NAME", "test-index")
    cloud = os.getenv("PINECONE_CLOUD", "aws")
    region = os.getenv("PINECONE_REGION", "us-east-1")

    pine_client = PineconeVectorClient(
        api_key=pinecone_key,
        index_name=index_name,
        dimension=1536,
        metric="cosine",
        cloud=cloud,
        region=region,
    )

    vectors = build_vectors()

    # Upsert батчами по 100 (рекомендованный лимит Pinecone)
    batch_size = 100
    for i in range(0, len(vectors), batch_size):
        batch = vectors[i : i + batch_size]
        result = pine_client.upsert_vectors(vectors=batch, namespace="cars")
        print(f"Upsert batch {i // batch_size + 1}: {result}")

    print("Index stats:", pine_client.describe_index_stats())


def _print_results(query: str, matches: list) -> None:
    """Красиво выводит результаты поиска: ID, score и текст каждого совпадения."""
    print(f"\n{'='*70}")
    print(f"  Запрос: {query}")
    print(f"{'='*70}")
    if not matches:
        print("  Совпадений не найдено.")
        return
    for rank, m in enumerate(matches, 1):
        vid   = m.get("id", "—")
        score = m.get("score", 0.0)
        text  = m.get("metadata", {}).get("text", "")
        print(f"  [{rank}] id={vid:<6}  score={score:.4f}  {text}")
    print()


def search_demo() -> None:
    """Демонстрация семантического поиска по индексу 'textembeddingmv'.

    Выполняет несколько запросов и выводит ID, score и текст каждого
    совпадения для наглядной проверки качества поиска.
    """
    pinecone_key = os.getenv("PINECONE_API_KEY")
    if not pinecone_key:
        raise ValueError("PINECONE_API_KEY is empty. Fill it in .env file.")

    pine_client = PineconeVectorClient(
        api_key=pinecone_key,
        index_name="textembeddingmv",
        dimension=1536,
        metric="cosine",
        cloud=os.getenv("PINECONE_CLOUD", "aws"),
        region=os.getenv("PINECONE_REGION", "us-east-1"),
    )

    queries = [
        "Какой автомобиль стал символом эпохи хиппи?",
        "Какой автомобиль имеет беспроводную связь Wi-Fi внутри салона?",
        "Расскажи про спортивные версии Nissan Juke",
        "Когда прекратили выпуск Volkswagen Beetle?",
        "Какой кроссовер подходит для городской парковки?",
    ]

    for query in queries:
        result = pine_client.query_vector(
            vector=get_embedding(query),
            top_k=5,
        )
        _print_results(query, result.get("matches", []))


if __name__ == "__main__":
    # upload_facts_to_index()  # закомментировано — данные уже загружены
    search_demo()
