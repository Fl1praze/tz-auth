from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, TYPE_CHECKING
from datetime import datetime

if TYPE_CHECKING:
    from app.admin.schemas import RoleResponse


class UserRegister(BaseModel):
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    middle_name: Optional[str] = Field(None, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8)
    password_confirm: str = Field(..., min_length=8)

    class Config:
        json_schema_extra = {
            "example": {
                "first_name": "Иван",
                "last_name": "Иванов",
                "middle_name": "Иванович",
                "email": "ivan@example.com",
                "password": "password123",
                "password_confirm": "password123"
            }
        }


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserUpdate(BaseModel):
    first_name: Optional[str] = Field(None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(None, min_length=1, max_length=100)
    middle_name: Optional[str] = Field(None, max_length=100)
    email: Optional[EmailStr] = None


class UserResponse(BaseModel):
    id: int
    first_name: str
    last_name: Optional[str]
    middle_name: Optional[str]
    email: str
    is_active: bool
    is_deleted: bool
    created_at: datetime
    role: Optional['RoleResponse'] = None

    class Config:
        from_attributes = True


class MockObjectResponse(BaseModel):
    id: int
    name: str
    description: str
    created_at: datetime

    class Config:
        from_attributes = True



