from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt
from jwt.exceptions import InvalidTokenError
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import User


password_hasher = PasswordHash.recommended()

DUMMY_HASH = password_hasher.hash(
    "dummy-password-for-timing-protection"
)


class AuthService:

    @staticmethod
    def hash_password(password: str) -> str:
        return password_hasher.hash(password)

    @staticmethod
    def verify_password(
        password: str,
        hashed_password: str,
    ) -> bool:
        return password_hasher.verify(
            password,
            hashed_password,
        )

    @staticmethod
    def authenticate_user(
        db: Session,
        email: str,
        password: str,
    ) -> User | None:

        email = email.strip().lower()

        user = db.scalar(
            select(User).where(User.email == email)
        )

        if user is None:
            password_hasher.verify(password, DUMMY_HASH)
            return None

        if not AuthService.verify_password(
            password,
            user.password_hash,
        ):
            return None

        if not user.is_active:
            return None

        return user

    @staticmethod
    def create_access_token(user: User) -> str:

        now = datetime.now(timezone.utc)

        expires_at = now + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )

        payload = {
            "sub": str(user.id),
            "role": user.role,
            "token_version": user.token_version,
            "type": "access",
            "iat": now,
            "exp": expires_at,
            "jti": str(uuid4()),
            "iss": "facilityops-ai",
            "aud": "facilityops-api",
        }

        return jwt.encode(
            payload,
            settings.JWT_SECRET_KEY,
            algorithm=settings.JWT_ALGORITHM,
        )

    @staticmethod
    def decode_access_token(token: str) -> dict:

        try:
            payload = jwt.decode(
                token,
                settings.JWT_SECRET_KEY,
                algorithms=[settings.JWT_ALGORITHM],
                issuer="facilityops-ai",
                audience="facilityops-api",
                options={
                    "require": [
                        "sub",
                        "exp",
                        "iat",
                        "jti",
                        "iss",
                        "aud",
                        "type",
                        "token_version",
                    ]
                },
            )

            if payload.get("type") != "access":
                raise ValueError("Invalid token type")

            return payload

        except InvalidTokenError as exc:
            raise ValueError(
                "Invalid or expired access token"
            ) from exc

    @staticmethod
    def get_user_from_token(
        db: Session,
        token: str,
    ) -> User:

        payload = AuthService.decode_access_token(token)

        try:
            user_id = int(payload["sub"])
        except (ValueError, TypeError) as exc:
            raise ValueError("Invalid token subject") from exc

        user = db.get(User, user_id)

        if user is None or not user.is_active:
            raise ValueError("Invalid or inactive user")

        if user.token_version != payload["token_version"]:
            raise ValueError("Access token has been revoked")

        return user