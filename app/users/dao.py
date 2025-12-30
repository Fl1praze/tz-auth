from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from typing import List
from datetime import datetime
from app.models import User, Permission, Role, role_permission
from app.dao.base import BaseDAO


class UserDAO(BaseDAO):
    model = User

    @classmethod
    async def find_by_id_with_role(cls, session: AsyncSession, user_id: int):
        """получение пользователя с ролью"""
        query = select(cls.model).options(
            selectinload(User.role).selectinload(Role.permissions)
        ).filter_by(id=user_id)
        result = await session.execute(query)
        return result.scalar_one_or_none()

    @classmethod
    async def find_one_or_none_by_email(cls, session: AsyncSession, email: str):
        """поиск пользователя по email"""
        query = select(cls.model).options(
            selectinload(User.role).selectinload(Role.permissions)
        ).filter_by(email=email)
        result = await session.execute(query)
        return result.scalar_one_or_none()

    @classmethod
    async def find_active_by_email(cls, session: AsyncSession, email: str):
        """поиск активного пользователя по email"""
        query = select(cls.model).options(
            selectinload(User.role).selectinload(Role.permissions)
        ).where(
            and_(cls.model.email == email, cls.model.is_deleted == False)
        )
        result = await session.execute(query)
        return result.scalar_one_or_none()

    @classmethod
    async def soft_delete(cls, session: AsyncSession, user_id: int):
        """мягкое удаление"""
        await cls.update(session, user_id, is_deleted=True, deleted_at=datetime.utcnow())

    @classmethod
    async def assign_role(cls, session: AsyncSession, user_id: int, role_id: int):
        """назначение роли"""
        await cls.update(session, user_id, role_id=role_id)

    @classmethod
    async def get_user_permissions(cls, session: AsyncSession, user_id: int) -> List[str]:
        """получение разрешений пользователя"""
        user = await cls.find_by_id_with_role(session, user_id)
        if not user or not user.role:
            return []
        
        query = select(Permission.name).join(
            role_permission, Permission.id == role_permission.c.permission_id
        ).where(role_permission.c.role_id == user.role_id)
        result = await session.execute(query)
        return [row[0] for row in result.all()]

