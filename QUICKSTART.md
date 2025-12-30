# Быстрый старт

Пошаговая инструкция для запуска проекта с нуля.

## Предварительные требования

- **Python 3.8+** - проверь версию: `python --version`
- **PostgreSQL 12+** - должен быть установлен и запущен
- **pip** - менеджер пакетов Python

## Шаг 1: Подготовка окружения

### 1.1. Клонируй репозиторий (если нужно)

Если проект еще не скачан, клонируй его или распакуй архив.

### 1.2. Перейди в папку проекта

```bash
cd tz
```

### 1.3. Создай виртуальное окружение (рекомендуется)

**Windows:**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**Linux/Mac:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

После активации в начале строки терминала появится `(.venv)`.

## Шаг 2: Установка зависимостей

```bash
pip install -r requirements.txt
```

Это установит все необходимые пакеты:
- FastAPI и Uvicorn (веб-сервер)
- SQLAlchemy (ORM)
- Alembic (миграции)
- asyncpg и psycopg2-binary (драйверы PostgreSQL)
- passlib (хеширование паролей)
- python-jose (JWT токены)
- pydantic (валидация данных)

## Шаг 3: Настройка базы данных

### 3.1. Создай файл `.env`

Создай файл `.env` в корне проекта (в папке `tz/`) со следующим содержимым:

```env
DB_HOST=localhost
DB_PORT=5432
DB_USER=postgres
DB_PASS=твой_пароль_от_postgres
DB_NAME=tz
SECRET_KEY=your-secret-key-change-this-in-production-minimum-32-characters
ALGORITHM=HS256
```

**Важно:**
- Замени `DB_PASS` на свой реальный пароль от PostgreSQL
- Замени `DB_NAME` на имя своей базы данных (можно оставить `tz`)
- В продакшене обязательно поменяй `SECRET_KEY` на сложный случайный ключ (минимум 32 символа)

**Генерация SECRET_KEY:**
```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

### 3.2. Создай базу данных PostgreSQL

Открой `psql` или используй pgAdmin и выполни:

```sql
CREATE DATABASE tz;
```

Или через командную строку:

**Windows:**
```powershell
createdb -U postgres tz
```

**Linux/Mac:**
```bash
createdb -U postgres tz
```

Если база данных с таким именем уже существует, используй другое имя и укажи его в `.env` в поле `DB_NAME`.

## Шаг 4: Применение миграций

Alembic уже настроен в проекте. Просто примени миграции:

```bash
alembic upgrade head
```

Эта команда создаст все необходимые таблицы в базе данных:
- `users` - пользователи
- `roles` - роли
- `permissions` - разрешения
- `resources` - ресурсы
- `role_permission` - связь ролей и разрешений
- `user_role` - связь пользователей и ролей

Если видишь ошибку о том, что база данных не существует, вернись к шагу 3.2.

## Шаг 5: Заполнение тестовыми данными

Запусти скрипт для создания тестовых данных:

```bash
python init_test_data.py
```

Скрипт создаст:
- **12 разрешений** (read, write, update, delete для mock_objects, products, orders)
- **3 роли:**
  - `admin` - все разрешения
  - `manager` - управление mock-объектами
  - `user` - только чтение mock-объектов
- **3 тестовых пользователя:**
  - `admin@example.com` / `admin123`
  - `manager@example.com` / `manager123`
  - `user@example.com` / `user123`

Скрипт можно запускать многократно - он обновит существующие данные, если они уже есть.

## Шаг 6: Запуск приложения

```bash
uvicorn main:app --reload
```

Флаг `--reload` включает автоматическую перезагрузку при изменении кода (для разработки).

Сервер запустится на **http://localhost:8000**

## Шаг 7: Проверка работы

Открой в браузере:

- **http://localhost:8000/docs** - Swagger UI (интерактивная документация API)
- **http://localhost:8000/redoc** - ReDoc (альтернативная документация)
- **http://localhost:8000/** - главная страница с информацией о проекте

## Тестовые пользователи

После шага 5 у тебя будут созданы следующие пользователи:

### 1. Администратор
- **Email:** `admin@example.com`
- **Пароль:** `admin123`
- **Права:** Полный доступ ко всем эндпоинтам

### 2. Менеджер
- **Email:** `manager@example.com`
- **Пароль:** `manager123`
- **Права:** Может управлять mock-объектами (создавать, обновлять, удалять)

### 3. Пользователь
- **Email:** `user@example.com`
- **Пароль:** `user123`
- **Права:** Может только читать mock-объекты

## Быстрая проверка через Swagger

1. Открой http://localhost:8000/docs
2. Найди эндпоинт `POST /api/v1/login`
3. Нажми "Try it out"
4. Введи данные пользователя:
   ```json
   {
     "email": "user@example.com",
     "password": "user123"
   }
   ```
5. Нажми "Execute"
6. Если видишь `200 OK` с сообщением "Успешный вход в систему" - всё работает!

Теперь попробуй:
- `GET /api/v1/me` - получить информацию о себе
- `GET /api/v1/mock-objects` - получить список mock-объектов

## Проверка через curl (опционально)

### 1. Вход как пользователь
```bash
curl -X POST "http://localhost:8000/api/v1/login" \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "user123"}' \
  -c cookies.txt
```

### 2. Получить информацию о себе
```bash
curl -X GET "http://localhost:8000/api/v1/me" -b cookies.txt
```

### 3. Получить mock-объекты
```bash
curl -X GET "http://localhost:8000/api/v1/mock-objects" -b cookies.txt
```

Должно вернуть список объектов.

### 4. Попробовать создать объект (должно быть 403)
```bash
curl -X POST "http://localhost:8000/api/v1/mock-objects?name=Тест&description=Описание" \
  -b cookies.txt
```

Вернется 403, потому что у пользователя нет права `write:mock_objects`.

### 5. Войти как менеджер и попробовать снова
```bash
curl -X POST "http://localhost:8000/api/v1/login" \
  -H "Content-Type: application/json" \
  -d '{"email": "manager@example.com", "password": "manager123"}' \
  -c cookies.txt

curl -X POST "http://localhost:8000/api/v1/mock-objects?name=Тест&description=Описание" \
  -b cookies.txt
```

Теперь должно работать!

### 6. Назначить роль пользователю (только для админа)

```bash
# Войти как админ
curl -X POST "http://localhost:8000/api/v1/login" \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@example.com", "password": "admin123"}' \
  -c cookies.txt

# Назначить роль manager пользователю с ID 1
curl -X POST "http://localhost:8000/api/v1/admin/users/1/role" \
  -H "Content-Type: application/json" \
  -d '{"role_id": 2}' \
  -b cookies.txt
```

## Что дальше?

- Почитай [README.md](README.md) для полного описания API
- Изучи [SCHEMA_DESCRIPTION.md](SCHEMA_DESCRIPTION.md) чтобы понять как работает система прав
- Поэкспериментируй с созданием новых ролей и разрешений через API
- Попробуй создать своего пользователя через `/api/v1/register`

## Решение проблем

### Ошибка: "database does not exist"
- Убедись что база данных создана (шаг 3.2)
- Проверь имя базы в `.env` файле (`DB_NAME`)

### Ошибка: "connection refused" или "could not connect"
- Убедись что PostgreSQL запущен
- Проверь настройки в `.env` (хост, порт, пользователь, пароль)

### Ошибка: "ModuleNotFoundError"
- Убедись что виртуальное окружение активировано
- Выполни `pip install -r requirements.txt` еще раз

### Ошибка при применении миграций
- Убедись что база данных создана и доступна
- Проверь что в `.env` указаны правильные настройки подключения
- Попробуй удалить папку `migrations/versions` и создать миграцию заново:
  ```bash
  alembic revision --autogenerate -m "Initial migration"
  alembic upgrade head
  ```

### Проблемы с кодировкой в Windows
- Если видишь кракозябры в выводе скриптов, это нормально для Windows
- Главное - чтобы скрипты выполнялись без ошибок

### Порт 8000 уже занят
- Измени порт при запуске: `uvicorn main:app --reload --port 8001`
- Или останови процесс, который занимает порт 8000

## Полезные команды

### Просмотр текущей версии миграций
```bash
alembic current
```

### Создание новой миграции
```bash
alembic revision --autogenerate -m "Описание изменений"
alembic upgrade head
```

### Откат миграции
```bash
alembic downgrade -1
```

### Просмотр истории миграций
```bash
alembic history
```

## Дополнительная информация

- **Документация FastAPI:** https://fastapi.tiangolo.com/
- **Документация SQLAlchemy:** https://docs.sqlalchemy.org/
- **Документация Alembic:** https://alembic.sqlalchemy.org/
