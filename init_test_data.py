"""
Скрипт для инициализации тестовых данных в БД.
Создает разрешения, роли и тестовых пользователей.
Можно запускать многократно - обновит существующие данные.
"""

import asyncio
from app.database import async_session_maker, engine
from app.models import Base, User, Role, Permission, Resource, role_permission, user_role
from app.users.dao import UserDAO
from app.admin.dao import RoleDAO, PermissionDAO, ResourceDAO
from app.users.auth import get_password_hash


async def init_test_data():
    """создание тестовых данных"""
    async with async_session_maker() as session:
        try:
            # создание разрешений
            permissions_data = [
                {"name": "read:mock_objects", "description": "Чтение mock-объектов"},
                {"name": "write:mock_objects", "description": "Создание mock-объектов"},
                {"name": "update:mock_objects", "description": "Обновление mock-объектов"},
                {"name": "delete:mock_objects", "description": "Удаление mock-объектов"},
                {"name": "read:products", "description": "Чтение продуктов"},
                {"name": "write:products", "description": "Создание продуктов"},
                {"name": "update:products", "description": "Обновление продуктов"},
                {"name": "delete:products", "description": "Удаление продуктов"},
                {"name": "read:orders", "description": "Чтение заказов"},
                {"name": "write:orders", "description": "Создание заказов"},
                {"name": "update:orders", "description": "Обновление заказов"},
                {"name": "delete:orders", "description": "Удаление заказов"},
            ]
            
            permissions = {}
            for perm_data in permissions_data:
                existing = await PermissionDAO.find_one_or_none_by_name(session, perm_data["name"])
                if existing:
                    permissions[perm_data["name"]] = existing
                    print(f"[OK] Разрешение '{perm_data['name']}' уже существует")
                else:
                    perm_id = await PermissionDAO.add(session, **perm_data)
                    perm = await PermissionDAO.find_by_id(session, perm_id)
                    permissions[perm_data["name"]] = perm
                    print(f"[OK] Создано разрешение '{perm_data['name']}'")
            
            await session.commit()
            
            # создание ролей
            roles_data = [
                {
                    "name": "admin",
                    "description": "Администратор - полный доступ",
                    "permission_ids": [p.id for p in permissions.values()]
                },
                {
                    "name": "manager",
                    "description": "Менеджер - управление mock-объектами",
                    "permission_ids": [
                        permissions["read:mock_objects"].id,
                        permissions["write:mock_objects"].id,
                        permissions["update:mock_objects"].id,
                        permissions["delete:mock_objects"].id,
                    ]
                },
                {
                    "name": "user",
                    "description": "Пользователь - только чтение",
                    "permission_ids": [
                        permissions["read:mock_objects"].id,
                    ]
                },
            ]
            
            roles = {}
            for role_data in roles_data:
                existing = await RoleDAO.find_one_or_none_by_name(session, role_data["name"])
                if existing:
                    # обновляем разрешения
                    await RoleDAO.set_permissions(session, existing.id, role_data["permission_ids"])
                    roles[role_data["name"]] = existing
                    print(f"[OK] Роль '{role_data['name']}' уже существует, разрешения обновлены")
                else:
                    role = await RoleDAO.create_with_permissions(
                        session,
                        name=role_data["name"],
                        description=role_data["description"],
                        permission_ids=role_data["permission_ids"]
                    )
                    roles[role_data["name"]] = role
                    print(f"[OK] Создана роль '{role_data['name']}'")
            
            await session.commit()
            
            # создание тестовых пользователей
            users_data = [
                {
                    "first_name": "Админ",
                    "last_name": "Админов",
                    "email": "admin@example.com",
                    "password": "admin123",
                    "role_names": ["admin"]
                },
                {
                    "first_name": "Менеджер",
                    "last_name": "Менеджеров",
                    "email": "manager@example.com",
                    "password": "manager123",
                    "role_names": ["manager"]
                },
                {
                    "first_name": "Пользователь",
                    "last_name": "Пользователев",
                    "email": "user@example.com",
                    "password": "user123",
                    "role_names": ["user"]
                },
            ]
            
            for user_data in users_data:
                existing = await UserDAO.find_one_or_none_by_email(session, user_data["email"])
                if existing:
                    # обновляем роль (берем первую из списка)
                    role_id = roles[user_data["role_names"][0]].id
                    await UserDAO.assign_role(session, existing.id, role_id)
                    print(f"[OK] Пользователь '{user_data['email']}' уже существует, роль обновлена")
                else:
                    hashed_password = get_password_hash(user_data["password"])
                    role_id = roles[user_data["role_names"][0]].id
                    user_id = await UserDAO.add(
                        session,
                        first_name=user_data["first_name"],
                        last_name=user_data["last_name"],
                        email=user_data["email"],
                        hashed_password=hashed_password,
                        role_id=role_id,
                        is_active=True
                    )
                    print(f"[OK] Создан пользователь '{user_data['email']}'")
            
            await session.commit()
            
            print("\n" + "="*50)
            print("[OK] Тестовые данные успешно созданы!")
            print("="*50)
            print("\nТестовые пользователи:")
            print("  - admin@example.com / admin123 (администратор)")
            print("  - manager@example.com / manager123 (менеджер)")
            print("  - user@example.com / user123 (пользователь)")
            print()
            
        except Exception as e:
            await session.rollback()
            print(f"[ERROR] Ошибка при создании тестовых данных: {e}")
            raise


async def create_tables():
    """создание таблиц в БД"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("[OK] Таблицы созданы")


async def main():
    """главная функция"""
    print("Инициализация тестовых данных...")
    print("="*50)
    
    # создаем таблицы если их нет
    await create_tables()
    print()
    
    # создаем тестовые данные
    await init_test_data()
    
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())

