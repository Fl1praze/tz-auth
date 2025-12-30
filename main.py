from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.users.routers import router as users_router
from app.admin.routers import router as admin_router

from app.users.schemas import UserResponse
from app.admin.schemas import RoleResponse
UserResponse.model_rebuild()

app = FastAPI(
    title="Система аутентификации и авторизации",
    description="Реализация ТЗ",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8000", "http://127.0.0.1:8000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(users_router)
app.include_router(admin_router)


@app.get("/")
async def root():
    return {
        "message": "Система аутентификации и авторизации",
        "docs": "/docs",
        "version": "1.0.0"
    }

