from sqlalchemy import select, insert, update, delete, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from typing import List
from app.models import Role, Permission, Resource, role_permission
from app.dao.base import BaseDAO


class RoleDAO(BaseDAO):
    model = Role

    @classmethod
    async def find_by_id_with_permissions(cls, session: AsyncSession, role_id: int):
        """получение роли с разрешениями"""
        query = select(cls.model).options(selectinload(Role.permissions)).filter_by(id=role_id)
        result = await session.execute(query)
        return result.scalar_one_or_none()

    @classmethod
    async def find_one_or_none_by_name(cls, session: AsyncSession, name: str):
        """поиск роли по имени"""
        return await cls.find_one_or_none(session, name=name)

    @classmethod
    async def find_all_with_permissions(cls, session: AsyncSession):
        """получение всех ролей"""
        query = select(cls.model).options(selectinload(Role.permissions))
        result = await session.execute(query)
        return list(result.scalars().all())

    @classmethod
    async def add_permissions(cls, session: AsyncSession, role_id: int, permission_ids: List[int]):
        """добавление разрешений"""
        for perm_id in permission_ids:
            query = insert(role_permission).values(role_id=role_id, permission_id=perm_id)
            await session.execute(query)
        await session.flush()

    @classmethod
    async def remove_permissions(cls, session: AsyncSession, role_id: int, permission_ids: List[int]):
        """удаление разрешений"""
        query = delete(role_permission).where(
            and_(
                role_permission.c.role_id == role_id,
                role_permission.c.permission_id.in_(permission_ids)
            )
        )
        await session.execute(query)
        await session.flush()

    @classmethod
    async def set_permissions(cls, session: AsyncSession, role_id: int, permission_ids: List[int]):
        """установка разрешений"""
        query = delete(role_permission).where(role_permission.c.role_id == role_id)
        await session.execute(query)
        await cls.add_permissions(session, role_id, permission_ids)

    @classmethod
    async def create_with_permissions(cls, session: AsyncSession, name: str, description: str = None, permission_ids: List[int] = None):
        """создание роли"""
        role_id = await cls.add(session, name=name, description=description)
        if permission_ids and role_id:
            await cls.add_permissions(session, role_id, permission_ids)
        return await cls.find_by_id_with_permissions(session, role_id)


class PermissionDAO(BaseDAO):
    model = Permission

    @classmethod
    async def find_one_or_none_by_name(cls, session: AsyncSession, name: str):
        """поиск разрешения по имени"""
        return await cls.find_one_or_none(session, name=name)


class ResourceDAO(BaseDAO):
    model = Resource

    @classmethod
    async def find_one_or_none_by_name(cls, session: AsyncSession, name: str):
        """поиск ресурса по имени"""
        return await cls.find_one_or_none(session, name=name)

