from fastapi import Request, Depends, HTTPException, status
from jose import jwt, JWTError, ExpiredSignatureError
from jose.exceptions import JWTClaimsError
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import settings
from app.database import get_async_session
from app.models import User
from app.users.dao import UserDAO


def get_token(request: Request) -> str:
    """получение токена из cookies или заголовка"""
    token = request.cookies.get('access_token')
    
    if not token:
        auth_header = request.headers.get('Authorization')
        if auth_header and auth_header.startswith('Bearer '):
            token = auth_header.split('Bearer ')[1]
    
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='Токен не найден. Необходима авторизация.'
        )
    return token


async def get_current_user(
    token: str = Depends(get_token),
    session: AsyncSession = Depends(get_async_session)
) -> User:
    """получение пользователя по токену"""
    try:
        payload = jwt.decode(
            token, 
            settings.SECRET_KEY, 
            algorithms=[settings.ALGORITHM]
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='Токен истек. Необходимо войти заново.'
        )
    except JWTClaimsError as e:
        if "Subject must be a string" in str(e) or "sub" in str(e).lower():
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail='Токен имеет неверный формат. Пожалуйста, войдите заново через /api/v1/login'
            )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f'Ошибка валидации токена: {str(e)}'
        )
    except jwt.JWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f'Неверный токен: {str(e)}'
        )
    
    token_type = payload.get('type')
    if token_type != 'access':
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='Неверный тип токена'
        )
    
    user_id_value = payload.get('sub')
    if not user_id_value:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='Неверный формат токена: отсутствует sub'
        )
    
    try:
        user_id = int(user_id_value)
    except (ValueError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f'Неверный формат токена: user_id должен быть числом, получено: {type(user_id_value).__name__}'
        )
    
    user = await UserDAO.find_by_id_with_role(session, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='Пользователь не найден'
        )
    
    if user.is_deleted:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='Аккаунт удален'
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='Аккаунт не активирован'
        )
    
    return user

