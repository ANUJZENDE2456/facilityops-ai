from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.services.auth_service import AuthService
from app.security.dependencies import require_admin
from app.routes.auth import serialize_user


router = APIRouter(
    prefix="/users",
    tags=["User Management"],
)

UserRole = Literal["ADMIN", "MANAGER", "VIEWER"]


class CreateUserRequest(BaseModel):
    full_name: str = Field(min_length=1, max_length=150)
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=12, max_length=128)
    role: UserRole = "VIEWER"


class UpdateUserRequest(BaseModel):
    full_name: str | None = Field(
        default=None,
        min_length=1,
        max_length=150,
    )
    role: UserRole | None = None
    is_active: bool | None = None


@router.get("/")
def list_users(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    users = db.scalars(
        select(User).order_by(User.id)
    ).all()

    return {
        "total_users": len(users),
        "active_users": sum(u.is_active for u in users),
        "users": [serialize_user(u) for u in users],
    }


@router.post("/", status_code=201)
def create_user(
    body: CreateUserRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    email = body.email.strip().lower()
    full_name = body.full_name.strip()

    if not full_name or "@" not in email:
        raise HTTPException(
            status_code=400,
            detail="Invalid name or email",
        )

    existing = db.scalar(
        select(User).where(User.email == email)
    )

    if existing:
        raise HTTPException(
            status_code=409,
            detail="Email already registered",
        )

    user = User(
        full_name=full_name,
        email=email,
        password_hash=AuthService.hash_password(
            body.password
        ),
        role=body.role,
        is_active=True,
        token_version=0,
    )

    db.add(user)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Unable to create user",
        )

    db.refresh(user)

    return serialize_user(user)


@router.get("/{user_id}")
def get_user(
    user_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    user = db.get(User, user_id)

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="User not found",
        )

    return serialize_user(user)


@router.patch("/{user_id}")
def update_user(
    user_id: int,
    body: UpdateUserRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    user = db.scalar(
        select(User)
        .where(User.id == user_id)
        .with_for_update()
    )

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="User not found",
        )

    # Prevent administrators from locking themselves out.
    if user.id == admin.id:

        if body.role is not None and body.role != "ADMIN":
            raise HTTPException(
                status_code=400,
                detail="Cannot change your own admin role",
            )

        if body.is_active is False:
            raise HTTPException(
                status_code=400,
                detail="Cannot deactivate your own account",
            )

    revoke_tokens = False

    if body.full_name is not None:
        name = body.full_name.strip()

        if not name:
            raise HTTPException(
                status_code=400,
                detail="Full name cannot be empty",
            )

        user.full_name = name

    if body.role is not None and body.role != user.role:
        user.role = body.role
        revoke_tokens = True

    if (
        body.is_active is not None
        and body.is_active != user.is_active
    ):
        user.is_active = body.is_active
        revoke_tokens = True

    if revoke_tokens:
        user.token_version += 1

    db.commit()
    db.refresh(user)

    return serialize_user(user)