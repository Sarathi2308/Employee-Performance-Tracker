from fastapi import status
from pwdlib import PasswordHash
from app.api.common import validate_string_length
from app.api.auth.schema import LoginRequest
from app.api.dependencies import create_token_pair, hash_token, rotate_refresh_token
from app.api.users.schema import UserRead
from app.models.user import User
from app.utils.common_utils import (
    CommonDependencies,
    CommonDependenciesHalf,
    CustomHTTPException,
    ErrorType,
)

password_hash = PasswordHash.recommended()


class AuthService:
    def __init__(
        self, common_deps: CommonDependencies | CommonDependenciesHalf
    ) -> None:
        self.db = common_deps.db

    def login(self, credentials: LoginRequest) -> dict[str, object]:
        validate_string_length(credentials.password, "password", 1, 128)
        user = User.get_by_email(self.db, credentials.email)
        if user is None or not password_hash.verify(credentials.password, user.password_hash):
            raise CustomHTTPException(
                status="-1",
                status_code=status.HTTP_401_UNAUTHORIZED,
                message="Incorrect email or password",
                code=ErrorType.AUTH_401_INVALID_CREDENTIALS,
                headers={"WWW-Authenticate": "Bearer"},
            )
        if user.status != "ACTIVE":
            raise CustomHTTPException(
                status="-1",
                status_code=status.HTTP_403_FORBIDDEN,
                message="Account is inactive",
                code=ErrorType.ACC_403_PERMISSION_DENIED,
            )
        user.token_version += 1
        tokens = create_token_pair(user)
        user.refresh_token_hash = hash_token(tokens["refresh_token"])
        self.db.commit()
        return {**tokens, "user": UserRead.model_validate(user)}

    def refresh(self, refresh_token: str) -> dict[str, str]:
        return rotate_refresh_token(self.db, refresh_token)

    def logout(self, user: User) -> dict[str, str]:
        user.token_version += 1
        user.refresh_token_hash = None
        self.db.commit()
        return {"message": "Logged out successfully"}
