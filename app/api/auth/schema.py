from pydantic import EmailStr

from app.api.users.schema import UserRead
from app.utils.common_utils import CustomModel


class LoginRequest(CustomModel):
    email: EmailStr
    password: str


class RefreshTokenRequest(CustomModel):
    refresh_token: str


class TokenPairRead(CustomModel):
    access_token: str
    refresh_token: str
    token_type: str


class LoginRead(TokenPairRead):
    user: UserRead
