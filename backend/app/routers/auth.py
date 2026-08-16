"""Auth router – handles user registration, login, and user profile."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.database import get_db
from app.models import User, Workspace
from app.core.security import (
    hash_password, verify_password, create_access_token, get_current_user
)
from app.services.log_service import log_async

router = APIRouter(prefix="/api/auth", tags=["auth"])


class UserRegisterSchema(BaseModel):
    email: EmailStr
    password: str
    full_name: str


class UserLoginSchema(BaseModel):
    email: EmailStr
    password: str


@router.post("/register")
async def register_user(payload: UserRegisterSchema, db: AsyncSession = Depends(get_db)):
    """Register a new user and create their default workspace."""
    result = await db.execute(select(User).where(User.email == payload.email.lower().strip()))
    existing = result.scalar_one_or_none()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Este email já se encontra registado."
        )

    user = User(
        email=payload.email.lower().strip(),
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
    )
    db.add(user)
    await db.flush()

    # Create default personal workspace
    workspace = Workspace(
        name="Workspace Principal",
        description="Espaço de trabalho pessoal padrão",
        owner_id=user.id,
    )
    db.add(workspace)
    await db.commit()
    await db.refresh(user)

    token = create_access_token({"sub": str(user.id), "email": user.email})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
        },
        "default_workspace_id": workspace.id,
    }


@router.post("/login")
async def login_user(payload: UserLoginSchema, db: AsyncSession = Depends(get_db)):
    """Authenticate user with email and password."""
    result = await db.execute(select(User).where(User.email == payload.email.lower().strip()))
    user = result.scalar_one_or_none()

    if not user or not verify_password(payload.password, user.hashed_password):
        await log_async(
            "WARNING",
            "auth.login_user",
            f"Tentativa de login falhada para {payload.email.lower().strip()}.",
            http_method="POST", http_path="/api/auth/login", status_code=401,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email ou palavra-passe incorretos."
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Conta de utilizador desativada."
        )

    # Get workspaces
    ws_result = await db.execute(select(Workspace).where(Workspace.owner_id == user.id))
    workspaces = ws_result.scalars().all()

    await log_async(
        "SUCCESS",
        "auth.login_user",
        f"Utilizador {user.email} autenticado com sucesso.",
        details={"user_id": user.id},
    )

    token = create_access_token({"sub": str(user.id), "email": user.email})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
        },
        "workspaces": [
            {"id": w.id, "name": w.name, "description": w.description} for w in workspaces
        ],
    }


@router.get("/me")
async def get_me(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Return currently authenticated user and their accessible workspaces."""
    ws_result = await db.execute(select(Workspace).where(Workspace.owner_id == current_user.id))
    workspaces = ws_result.scalars().all()

    return {
        "user": {
            "id": current_user.id,
            "email": current_user.email,
            "full_name": current_user.full_name,
        },
        "workspaces": [
            {"id": w.id, "name": w.name, "description": w.description} for w in workspaces
        ],
    }
