from fastapi import APIRouter, Depends, HTTPException, status, Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from typing import List
from datetime import datetime

from app.database import get_async_session
from app.models import User
from app.users.dao import UserDAO
from app.admin.dao import RoleDAO
from app.users.schemas import (
    UserRegister, UserLogin, UserUpdate, UserResponse, MockObjectResponse
)
from app.users.auth import get_password_hash, verify_password, create_access_token, create_refresh_token
from app.users.dependencies import get_current_user

router = APIRouter(prefix='/api/v1', tags=['Auth & Users'])


@router.post('/register', status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserRegister,
    session: AsyncSession = Depends(get_async_session)
):
    """регистрация"""
    if user_data.password != user_data.password_confirm:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='Пароли не совпадают'
        )
    
    existing_user = await UserDAO.find_one_or_none_by_email(session, user_data.email)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail='Пользователь с таким email уже существует'
        )
    
    try:
        # получаем роль "user" по умолчанию
        default_role = await RoleDAO.find_one_or_none_by_name(session, "user")
        if not default_role:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail='Роль "user" не найдена в системе. Обратитесь к администратору.'
            )
        
        hashed_password = get_password_hash(user_data.password)
        user_id = await UserDAO.add(
            session,
            first_name=user_data.first_name,
            last_name=user_data.last_name,
            middle_name=user_data.middle_name,
            email=user_data.email,
            hashed_password=hashed_password,
            role_id=default_role.id,
            is_active=True
        )
        await session.commit()
    except IntegrityError as e:
        await session.rollback()
        error_str = str(e.orig) if hasattr(e, 'orig') else str(e)
        if "email" in error_str.lower() or "users_email_key" in error_str.lower():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail='Пользователь с таким email уже существует'
            )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail='Пользователь с такими данными уже существует'
        )
    
    return {
        "message": "Пользователь успешно зарегистрирован",
        "user_id": user_id
    }


@router.post('/login', status_code=status.HTTP_200_OK)
async def login(
    user_data: UserLogin,
    response: Response,
    session: AsyncSession = Depends(get_async_session)
):
    """вход"""
    user = await UserDAO.find_active_by_email(session, user_data.email)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='Неверный email или пароль'
        )
    
    if not verify_password(user_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='Неверный email или пароль'
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='Аккаунт не активирован'
        )
    
    access_token = create_access_token(data={"sub": str(user.id)})
    refresh_token = create_refresh_token(data={"sub": str(user.id)})
    
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        max_age=1800,
        secure=False,
        samesite="lax"
    )
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        max_age=604800,
        secure=False,
        samesite="lax"
    )
    
    return {
        "message": "Успешный вход в систему",
        "access_token": access_token,
        "token_type": "bearer"
    }


@router.post('/logout', status_code=status.HTTP_200_OK)
async def logout(response: Response):
    """выход"""
    response.delete_cookie(key="access_token")
    response.delete_cookie(key="refresh_token")
    return {"message": "Успешный выход из системы"}


@router.get('/me', response_model=UserResponse, status_code=status.HTTP_200_OK)
async def get_current_user_info(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session)
):
    """информация о текущем пользователе"""
    user = await UserDAO.find_by_id_with_role(session, current_user.id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='Пользователь не найден'
        )
    return user


@router.put('/me', response_model=UserResponse, status_code=status.HTTP_200_OK)
async def update_current_user(
    user_data: UserUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session)
):
    """обновление данных"""
    update_data = {}
    if user_data.first_name is not None:
        update_data['first_name'] = user_data.first_name
    if user_data.last_name is not None:
        update_data['last_name'] = user_data.last_name
    if user_data.middle_name is not None:
        update_data['middle_name'] = user_data.middle_name
    if user_data.email is not None:
        existing = await UserDAO.find_one_or_none_by_email(session, user_data.email)
        if existing and existing.id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail='Email уже используется'
            )
        update_data['email'] = user_data.email
    
    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='Нет данных для обновления'
        )
    
    try:
        await UserDAO.update(session, current_user.id, **update_data)
        await session.commit()
    except IntegrityError as e:
        await session.rollback()
        error_str = str(e.orig) if hasattr(e, 'orig') else str(e)
        if "email" in error_str.lower():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail='Email уже используется'
            )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail='Ошибка обновления данных'
        )
    
    updated_user = await UserDAO.find_by_id_with_roles(session, current_user.id)
    return updated_user


@router.delete('/me', status_code=status.HTTP_200_OK)
async def delete_current_user(
    response: Response,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session)
):
    """удаление аккаунта"""
    await UserDAO.soft_delete(session, current_user.id)
    await session.commit()
    
    response.delete_cookie(key="access_token")
    response.delete_cookie(key="refresh_token")
    
    return {"message": "Аккаунт успешно удален"}


mock_objects = [
    {"id": 1, "name": "Объект 1", "description": "Описание объекта 1", "created_at": datetime.utcnow()},
    {"id": 2, "name": "Объект 2", "description": "Описание объекта 2", "created_at": datetime.utcnow()},
    {"id": 3, "name": "Объект 3", "description": "Описание объекта 3", "created_at": datetime.utcnow()},
]


@router.get('/mock-objects', response_model=List[MockObjectResponse])
async def get_mock_objects(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session)
):
    """список mock-объектов"""
    user_permissions = await UserDAO.get_user_permissions(session, current_user.id)
    if "read:mock_objects" not in user_permissions:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='Недостаточно прав. Требуется разрешение: read:mock_objects'
        )
    return mock_objects


@router.get('/mock-objects/{object_id}', response_model=MockObjectResponse)
async def get_mock_object(
    object_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session)
):
    """получение mock-объекта"""
    user_permissions = await UserDAO.get_user_permissions(session, current_user.id)
    if "read:mock_objects" not in user_permissions:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='Недостаточно прав. Требуется разрешение: read:mock_objects'
        )
    
    obj = next((o for o in mock_objects if o["id"] == object_id), None)
    if not obj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='Объект не найден'
        )
    return obj


@router.post('/mock-objects', response_model=MockObjectResponse, status_code=status.HTTP_201_CREATED)
async def create_mock_object(
    name: str,
    description: str,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session)
):
    """создание mock-объекта"""
    user_permissions = await UserDAO.get_user_permissions(session, current_user.id)
    if "write:mock_objects" not in user_permissions:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='Недостаточно прав. Требуется разрешение: write:mock_objects'
        )
    
    new_id = max([o["id"] for o in mock_objects], default=0) + 1
    new_obj = {
        "id": new_id,
        "name": name,
        "description": description,
        "created_at": datetime.utcnow()
    }
    mock_objects.append(new_obj)
    return new_obj


@router.put('/mock-objects/{object_id}', response_model=MockObjectResponse, status_code=status.HTTP_200_OK)
async def update_mock_object(
    object_id: int,
    name: str = None,
    description: str = None,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session)
):
    """обновление mock-объекта"""
    user_permissions = await UserDAO.get_user_permissions(session, current_user.id)
    if "update:mock_objects" not in user_permissions:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='Недостаточно прав. Требуется разрешение: update:mock_objects'
        )
    
    obj = next((o for o in mock_objects if o["id"] == object_id), None)
    if not obj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='Объект не найден'
        )
    
    if name is None and description is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='Необходимо указать хотя бы одно поле для обновления'
        )
    
    if name is not None:
        if not name.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail='Имя объекта не может быть пустым'
            )
        obj["name"] = name
    if description is not None:
        obj["description"] = description
    
    return obj


@router.delete('/mock-objects/{object_id}', status_code=status.HTTP_204_NO_CONTENT)
async def delete_mock_object(
    object_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session)
):
    """удаление mock-объекта"""
    user_permissions = await UserDAO.get_user_permissions(session, current_user.id)
    if "delete:mock_objects" not in user_permissions:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='Недостаточно прав. Требуется разрешение: delete:mock_objects'
        )
    
    global mock_objects
    obj = next((o for o in mock_objects if o["id"] == object_id), None)
    if not obj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='Объект не найден'
        )
    
    mock_objects = [o for o in mock_objects if o["id"] != object_id]
    return None

