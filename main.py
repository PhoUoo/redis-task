import redis
import psycopg2
import json
# Подключение к Redis
r = redis.Redis(host='127.0.0.1', port=6379, db=0)
# Подключение к PostgreSQL
conn = psycopg2.connect(
    host="localhost",
    port=5432,
    database="redis_task",
    user="postgres",
    password="postgres"
)
cur = conn.cursor()
def get_data_from_db(key):
    """
    Получает данные по ключу:
    1 Проверяет Redis (если есть — возвращает из кеша).
    2 Если нет в Redis — запрашивает из PostgreSQL, кеширует и
возвращает.
 
    Возвращает: данные (str) и источник ('redis' или 'postgresql')
    """
    # Шаг 1: Проверяем Redis
    if r.exists(key):
        data = r.get(key).decode('utf-8')
        print(f"[ИСТОЧНИК: Redis] Получены данные по ключу '{key}': {data}")
        return data, 'redis'
 
    # Шаг 2: Если в Redis нет — запрашиваем из PostgreSQL
    try:
        cur.execute("SELECT name, email, role, last_login FROM users WHERE id = %s", (key))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Запись с id={key} не найдена в БД")
        # Формируем данные (например, в JSON)
        data_dict = {
            'id': key,
            'name': row[0],
            'email': row[1],
            'role': row[2],
            'last_login': str(row[3]) if row[3] else None
        }
        data_json = json.dumps(data_dict, ensure_ascii=False)
        # Кешируем в Redis (TTL = 1 час)
        r.setex(key, 3600, data_json)  # setex: устанавливает ключ + TTL
        print(f"[ИСТОЧНИК: PostgreSQL] Данные по ключу '{key}' загружены и закэшированы в Redis: {data_json}")
        return data_json, 'postgresql'
    except Exception as e:
        print(f"Ошибка при запросе к БД: {e}")
        raise
# Пример использования
if __name__ == "__main__":
    key = "1"  # ID пользователя
    try:
        data, source = get_data_from_db(key)
        print(f"\nИтоговые данные (источник: {source}):")
        print(data)
    except Exception as e:
        print(f"Не удалось получить данные: {e}")
    # Закрываем соединения
    cur.close()
    conn.close()