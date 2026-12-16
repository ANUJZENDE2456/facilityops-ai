import os
from getpass import getpass

from sqlalchemy import select

from app.database import SessionLocal
from app.models import User
from app.services.auth_service import AuthService


def main():

    with SessionLocal() as db:

        url = db.get_bind().url
        host = url.host or ""

        is_local = (
            host in {"localhost", "127.0.0.1"}
            and url.port == 5434
        )

        is_production_allowed = (
            host.endswith(".neon.tech")
            and os.getenv("ALLOW_PRODUCTION_ADMIN_CREATION") == "true"
            and host == os.getenv("EXPECTED_PRODUCTION_DB_HOST")
            and url.database == os.getenv(
                "EXPECTED_PRODUCTION_DB_NAME"
            )
        )

        if not (is_local or is_production_allowed):
            raise RuntimeError(
                "Admin creation target is not authorized."
            )

        print(f"Database target: {host}")
        print(f"Database name: {url.database}")

        print("=== FacilityOps Admin Setup ===")


        full_name = input("Full name: ").strip()
        email = input("Email: ").strip().lower()

        if not full_name or len(full_name) > 150:
            print("Invalid full name.")
            return

        if "@" not in email or len(email) > 255:
            print("Invalid email.")
            return

        existing = db.scalar(
            select(User).where(User.email == email)
        )

        if existing:
            print("User already exists.")
            return

        password = getpass("Password: ")
        confirm = getpass("Confirm password: ")

        if password != confirm:
            print("Passwords do not match.")
            return

        if not 12 <= len(password) <= 128:
            print("Password must contain 12–128 characters.")
            return

        user = User(
            full_name=full_name,
            email=email,
            password_hash=AuthService.hash_password(password),
            role="ADMIN",
            is_active=True,
            token_version=0,
        )

        db.add(user)
        db.commit()
        db.refresh(user)

        print("Admin account created successfully.")
        print("User ID:", user.id)
        print("Email:", user.email)
        print("Role:", user.role)


if __name__ == "__main__":
    main()