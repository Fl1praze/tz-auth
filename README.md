# Система аутентификации и авторизации

Собственная реализация системы управления доступом на основе ролей (RBAC). Все сделано с нуля, без использования встроенных возможностей фреймворка.

## Что умеет

### Работа с пользователями
- Регистрация с проверкой паролей
- Вход/выход через JWT токены (хранятся в httpOnly cookies)
- Обновление своих данных
- Мягкое удаление аккаунта (пользователь удаляется, но данные остаются в БД)

### Система прав доступа
- Роли и разрешения настраиваются через API
- Проверка прав на каждом эндпоинте
- 401 если не залогинен, 403 если нет прав
- Админы могут управлять ролями, разрешениями и ресурсами

### Mock-объекты
- Простые объекты для демонстрации работы системы доступа
- Разные уровни: чтение, создание, обновление, удаление

## Быстрый старт

### Требования
- Python 3.8+
- PostgreSQL 12+
- pip

### Шаги запуска

1. **Клонируй репозиторий и перейди в папку проекта**
   ```bash
   cd tz
   ```

2. **Создай виртуальное окружение (рекомендуется)**
   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   # Linux/Mac:
   source .venv/bin/activate
   ```

3. **Установи зависимости**
   ```bash
   pip install -r requirements.txt
   ```

4. **Создай файл `.env` в корне проекта**
   ```env
   DB_HOST=localhost
   DB_PORT=5432
   DB_USER=postgres
   DB_PASS=ваш_пароль_от_postgres
   DB_NAME=tz
   SECRET_KEY=your-secret-key-change-this-in-production-minimum-32-characters
   ALGORITHM=HS256
   ```
   **Важно:** Замени `DB_PASS` на свой пароль от PostgreSQL и `DB_NAME` на имя своей базы данных.

5. **Создай базу данных PostgreSQL**
   ```sql
   CREATE DATABASE tz;
   ```
   Или через командную строку:
   ```bash
   createdb -U postgres tz
   ```

6. **Примени миграции**
   ```bash
   alembic upgrade head
   ```

7. **Заполни тестовыми данными**
   ```bash
   python init_test_data.py
   ```

8. **Запусти сервер**
   ```bash
   uvicorn main:app --reload
   ```

Сервер будет доступен на http://localhost:8000

**Подробная инструкция:** [QUICKSTART.md](QUICKSTART.md)

## Структура проекта

```
tz/
├── app/
│   ├── __init__.py
│   ├── models.py          # модели БД (SQLAlchemy)
│   ├── database.py        # подключение к БД
│   ├── config.py          # настройки из .env
│   ├── dao/
│   │   └── base.py        # базовый DAO
│   ├── users/             # модуль пользователей
│   │   ├── routers.py     # роуты: регистрация, вход, /me, mock-объекты
│   │   ├── dao.py         # UserDAO, методы работы с пользователями
│   │   ├── schemas.py     # схемы для пользователей
│   │   ├── auth.py        # хеширование паролей, JWT токены
│   │   └── dependencies.py # получение текущего пользователя
│   ├── admin/             # модуль администратора
│   │   ├── routers.py     # роуты: роли, разрешения, ресурсы, назначение ролей
│   │   ├── dao.py         # RoleDAO, PermissionDAO, ResourceDAO
│   │   └── schemas.py     # схемы для админских операций
│   └── migrations/        # миграции Alembic
│       ├── versions/      # файлы миграций
│       └── env.py        # конфигурация Alembic
├── main.py                # точка входа FastAPI
├── init_test_data.py      # скрипт для тестовых данных
├── alembic.ini            # конфигурация Alembic
├── requirements.txt       # зависимости Python
└── .env                   # настройки окружения (создать вручную)
```

## API эндпоинты

### Аутентификация
- `POST /api/v1/register` - регистрация
- `POST /api/v1/login` - вход
- `POST /api/v1/logout` - выход
- `GET /api/v1/me` - информация о себе
- `PUT /api/v1/me` - обновить свои данные
- `DELETE /api/v1/me` - удалить аккаунт

### Управление ролями (только админы)
- `POST /api/v1/admin/roles` - создать роль
- `GET /api/v1/admin/roles` - список ролей
- `GET /api/v1/admin/roles/{id}` - получить роль
- `PUT /api/v1/admin/roles/{id}` - обновить роль
- `DELETE /api/v1/admin/roles/{id}` - удалить роль

### Управление разрешениями (только админы)
- `POST /api/v1/admin/permissions` - создать разрешение
- `GET /api/v1/admin/permissions` - список разрешений
- `GET /api/v1/admin/permissions/{id}` - получить разрешение
- `PUT /api/v1/admin/permissions/{id}` - обновить разрешение
- `DELETE /api/v1/admin/permissions/{id}` - удалить разрешение

### Управление ресурсами (только админы)
- `POST /api/v1/admin/resources` - создать ресурс
- `GET /api/v1/admin/resources` - список ресурсов
- `PUT /api/v1/admin/resources/{id}` - обновить ресурс
- `DELETE /api/v1/admin/resources/{id}` - удалить ресурс

### Назначение ролей (только админы)
- `POST /api/v1/admin/users/{user_id}/role` - назначить роль пользователю

### Mock-объекты
- `GET /api/v1/mock-objects` - список (нужно `read:mock_objects`)
- `GET /api/v1/mock-objects/{id}` - получить (нужно `read:mock_objects`)
- `POST /api/v1/mock-objects` - создать (нужно `write:mock_objects`)
- `PUT /api/v1/mock-objects/{id}` - обновить (нужно `update:mock_objects`)
- `DELETE /api/v1/mock-objects/{id}` - удалить (нужно `delete:mock_objects`)

## Тестовые пользователи

После запуска `init_test_data.py`:

- **Админ**: `admin@example.com` / `admin123` (все права)
- **Менеджер**: `manager@example.com` / `manager123` (управление mock-объектами)
- **Пользователь**: `user@example.com` / `user123` (только чтение)

## Примеры

### Регистрация
```bash
curl -X POST "http://localhost:8000/api/v1/register" \
  -H "Content-Type: application/json" \
  -d '{
    "first_name": "Иван",
    "last_name": "Иванов",
    "email": "ivan@example.com",
    "password": "password123",
    "password_confirm": "password123"
  }'
```

### Вход
```bash
curl -X POST "http://localhost:8000/api/v1/login" \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "user123"}' \
  -c cookies.txt
```

### Получить mock-объекты
```bash
curl -X GET "http://localhost:8000/api/v1/mock-objects" -b cookies.txt
```

## Как работает система прав

Пользователь → Роль → Разрешения → Доступ к ресурсам

1. Пользователю назначается роль (одна роль на пользователя)
2. У роли есть набор разрешений (например: `read:products`, `write:orders`)
3. При обращении к эндпоинту проверяется, есть ли у пользователя нужное разрешение
4. Если нет - возвращается 403
5. При регистрации автоматически назначается роль "user" (только чтение)

Подробнее в [SCHEMA_DESCRIPTION.md](SCHEMA_DESCRIPTION.md)

## Технологии

- FastAPI - веб-фреймворк
- SQLAlchemy - ORM
- PostgreSQL - БД
- JWT - токены
- Argon2 - хеширование паролей

## Особенности

- Собственная реализация аутентификации (не используем встроенные возможности FastAPI)
- Токены в httpOnly cookies для безопасности
- Мягкое удаление пользователей (данные остаются для аудита)
- Гибкая система прав через БД
- Проверка прав на каждом эндпоинте

## Документация API

После запуска сервера:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Решение проблем

Если что-то не работает:

1. **Проверь что PostgreSQL запущен**
   - Windows: через Services или Task Manager
   - Linux: `sudo systemctl status postgresql`
   - Mac: `brew services list`

2. **Проверь настройки в `.env`**
   - Все поля должны быть заполнены
   - Пароль от PostgreSQL должен быть правильным
   - Имя базы данных должно существовать

3. **Проверь логи сервера**
   - Ошибки выводятся в консоль при запуске `uvicorn`
   - Проверь что нет ошибок подключения к БД

4. **Проверь что миграции применены**
   ```bash
   alembic current
   ```
   Должна быть видна последняя миграция

5. **Проверь что тестовые данные созданы**
   - Запусти `python init_test_data.py` еще раз
   - Должно быть сообщение об успешном создании

**Подробная инструкция по решению проблем:** [QUICKSTART.md](QUICKSTART.md#решение-проблем)
