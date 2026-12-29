from pwdlib import PasswordHash
from sqlalchemy import select

from app.config import get_settings
from app.database.main.mysql import get_session_factory
from app.models.user import User
from app.utils.common_utils import RoleID, set_user_role


def main() -> None:
    settings = get_settings()
    email = (settings.admin_email or "").strip().lower()
    password = settings.admin_password or ""
    full_name = settings.admin_full_name.strip()
    if not email or len(password) < 4:
        raise SystemExit("Set ADMIN_EMAIL and an ADMIN_PASSWORD of at least 4 characters.")

    with get_session_factory()() as db:
        existing = db.scalar(select(User).where(User.email == email))
        if existing is not None:
            raise SystemExit("A user with ADMIN_EMAIL already exists.")
        admin = User(
            email=email,
            full_name=full_name,
            role=set_user_role(RoleID.ADMIN),
            status="ACTIVE",
            password_hash=PasswordHash.recommended().hash(password),
        )
        db.add(admin)
        db.commit()
    print(f"Administrator account created for {email}.")


if __name__ == "__main__":
    main()
