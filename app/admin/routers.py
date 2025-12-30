from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from app.database import get_async_session
from app.models import User
from app.admin.dao import RoleDAO, PermissionDAO, ResourceDAO
from app.users.dao import UserDAO
from app.admin.schemas import (
    RoleCreate, RoleUpdate, RoleResponse,
    PermissionCreate, PermissionUpdate, PermissionResponse,
    ResourceCreate, ResourceUpdate, ResourceResponse,
    UserRoleAssign
)
from app.users.schemas import UserResponse
from app.users.dependencies import get_current_user

router = APIRouter(prefix='/api/v1/admin', tags=['Admin'])


@router.post('/roles', response_model=RoleResponse, status_code=status.HTTP_201_CREATED)
async def create_role(
    role_data: RoleCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session)
):
    """создание роли"""
    if not current_user.role or current_user.role.name != 'admin':
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='Требуются права администратора'
        )
    
    existing = await RoleDAO.find_one_or_none_by_name(session, role_data.name)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail='Роль с таким именем уже существует'
        )
    
    role = await RoleDAO.create_with_permissions(
        session,
        name=role_data.name,
        description=role_data.description,
        permission_ids=role_data.permission_ids
    )
    await session.commit()
    
    role = await RoleDAO.find_by_id_with_permissions(session, role.id)
    return role


@router.get('/roles', response_model=List[RoleResponse])
async def get_all_roles(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session)
):
    """список ролей"""
    if not current_user.role or current_user.role.name != 'admin':
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='Требуются права администратора'
        )
    
    roles = await RoleDAO.find_all_with_permissions(session)
    return roles


@router.get('/roles/{role_id}', response_model=RoleResponse)
async def get_role(
    role_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session)
):
    """получение роли"""
    if not current_user.role or current_user.role.name != 'admin':
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='Требуются права администратора'
        )
    
    role = await RoleDAO.find_by_id_with_permissions(session, role_id)
    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='Роль не найдена'
        )
    return role


@router.put('/roles/{role_id}', response_model=RoleResponse)
async def update_role(
    role_id: int,
    role_data: RoleUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session)
):
    """обновление роли"""
    if not current_user.role or current_user.role.name != 'admin':
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='Требуются права администратора'
        )
    
    role = await RoleDAO.find_by_id(session, role_id)
    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='Роль не найдена'
        )
    
    update_data = {}
    if role_data.name:
        existing = await RoleDAO.find_one_or_none_by_name(session, role_data.name)
        if existing and existing.id != role_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail='Роль с таким именем уже существует'
            )
        update_data['name'] = role_data.name
    if role_data.description is not None:
        update_data['description'] = role_data.description
    
    await RoleDAO.update(session, role_id, **update_data)
    if role_data.permission_ids is not None:
        await RoleDAO.set_permissions(session, role_id, role_data.permission_ids)
    await session.commit()
    
    updated_role = await RoleDAO.find_by_id_with_permissions(session, role_id)
    return updated_role


@router.delete('/roles/{role_id}', status_code=status.HTTP_204_NO_CONTENT)
async def delete_role(
    role_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session)
):
    """удаление роли"""
    if not current_user.role or current_user.role.name != 'admin':
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='Требуются права администратора'
        )
    
    role = await RoleDAO.find_by_id(session, role_id)
    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='Роль не найдена'
        )
    
    await RoleDAO.delete(session, role_id)
    await session.commit()
    
    return None


@router.post('/users/{user_id}/role', status_code=status.HTTP_200_OK)
async def assign_user_role(
    user_id: int,
    role_data: UserRoleAssign,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session)
):
    """назначение роли пользователю"""
    if not current_user.role or current_user.role.name != 'admin':
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='Требуются права администратора'
        )
    
    user = await UserDAO.find_by_id(session, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='Пользователь не найден'
        )
    
    if user.is_deleted:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='Нельзя назначить роль удаленному пользователю'
        )
    
    role = await RoleDAO.find_by_id(session, role_data.role_id)
    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f'Роль с ID {role_data.role_id} не найдена'
        )
    
    await UserDAO.assign_role(session, user_id, role_data.role_id)
    await session.commit()
    
    updated_user = await UserDAO.find_by_id_with_role(session, user_id)
    return {
        "message": "Роль успешно назначена",
        "user": UserResponse.model_validate(updated_user)
    }


@router.post('/permissions', response_model=PermissionResponse, status_code=status.HTTP_201_CREATED)
async def create_permission(
    permission_data: PermissionCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session)
):
    """создание разрешения"""
    if not current_user.role or current_user.role.name != 'admin':
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='Требуются права администратора'
        )
    
    existing = await PermissionDAO.find_one_or_none_by_name(session, permission_data.name)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail='Разрешение с таким именем уже существует'
        )
    
    permission_id = await PermissionDAO.add(
        session,
        name=permission_data.name,
        description=permission_data.description
    )
    await session.commit()
    
    permission = await PermissionDAO.find_by_id(session, permission_id)
    return permission


@router.get('/permissions', response_model=List[PermissionResponse])
async def get_all_permissions(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session)
):
    """список разрешений"""
    if not current_user.role or current_user.role.name != 'admin':
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='Требуются права администратора'
        )
    
    permissions = await PermissionDAO.find_all(session)
    return permissions


@router.get('/permissions/{permission_id}', response_model=PermissionResponse)
async def get_permission(
    permission_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session)
):
    """получение разрешения"""
    if not current_user.role or current_user.role.name != 'admin':
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='Требуются права администратора'
        )
    
    permission = await PermissionDAO.find_by_id(session, permission_id)
    if not permission:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='Разрешение не найдено'
        )
    return permission


@router.put('/permissions/{permission_id}', response_model=PermissionResponse)
async def update_permission(
    permission_id: int,
    permission_data: PermissionUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session)
):
    """обновление разрешения"""
    if not current_user.role or current_user.role.name != 'admin':
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='Требуются права администратора'
        )
    
    permission = await PermissionDAO.find_by_id(session, permission_id)
    if not permission:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='Разрешение не найдено'
        )
    
    update_data = {}
    if permission_data.name:
        existing = await PermissionDAO.find_one_or_none_by_name(session, permission_data.name)
        if existing and existing.id != permission_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail='Разрешение с таким именем уже существует'
            )
        update_data['name'] = permission_data.name
    if permission_data.description is not None:
        update_data['description'] = permission_data.description
    
    await PermissionDAO.update(session, permission_id, **update_data)
    await session.commit()
    
    updated_permission = await PermissionDAO.find_by_id(session, permission_id)
    return updated_permission


@router.delete('/permissions/{permission_id}', status_code=status.HTTP_204_NO_CONTENT)
async def delete_permission(
    permission_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session)
):
    """удаление разрешения"""
    if not current_user.role or current_user.role.name != 'admin':
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='Требуются права администратора'
        )
    
    permission = await PermissionDAO.find_by_id(session, permission_id)
    if not permission:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='Разрешение не найдено'
        )
    
    await PermissionDAO.delete(session, permission_id)
    await session.commit()
    
    return None


@router.post('/resources', response_model=ResourceResponse, status_code=status.HTTP_201_CREATED)
async def create_resource(
    resource_data: ResourceCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session)
):
    """создание ресурса"""
    if not current_user.role or current_user.role.name != 'admin':
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='Требуются права администратора'
        )
    
    existing = await ResourceDAO.find_one_or_none_by_name(session, resource_data.name)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail='Ресурс с таким именем уже существует'
        )
    
    resource_id = await ResourceDAO.add(
        session,
        name=resource_data.name,
        description=resource_data.description
    )
    await session.commit()
    
    resource = await ResourceDAO.find_by_id(session, resource_id)
    return resource


@router.get('/resources', response_model=List[ResourceResponse])
async def get_all_resources(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session)
):
    """список ресурсов"""
    if not current_user.role or current_user.role.name != 'admin':
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='Требуются права администратора'
        )
    
    resources = await ResourceDAO.find_all(session)
    return resources


@router.put('/resources/{resource_id}', response_model=ResourceResponse)
async def update_resource(
    resource_id: int,
    resource_data: ResourceUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session)
):
    """обновление ресурса"""
    if not current_user.role or current_user.role.name != 'admin':
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='Требуются права администратора'
        )
    
    resource = await ResourceDAO.find_by_id(session, resource_id)
    if not resource:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='Ресурс не найден'
        )
    
    update_data = {}
    if resource_data.name:
        existing = await ResourceDAO.find_one_or_none_by_name(session, resource_data.name)
        if existing and existing.id != resource_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail='Ресурс с таким именем уже существует'
            )
        update_data['name'] = resource_data.name
    if resource_data.description is not None:
        update_data['description'] = resource_data.description
    
    await ResourceDAO.update(session, resource_id, **update_data)
    await session.commit()
    
    updated_resource = await ResourceDAO.find_by_id(session, resource_id)
    return updated_resource


@router.delete('/resources/{resource_id}', status_code=status.HTTP_204_NO_CONTENT)
async def delete_resource(
    resource_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session)
):
    """удаление ресурса"""
    if not current_user.role or current_user.role.name != 'admin':
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='Требуются права администратора'
        )
    
    resource = await ResourceDAO.find_by_id(session, resource_id)
    if not resource:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='Ресурс не найден'
        )
    
    await ResourceDAO.delete(session, resource_id)
    await session.commit()
    
    return None



