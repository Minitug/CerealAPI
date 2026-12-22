from pydantic import BaseModel, SecretStr


class LoginRequest(BaseModel):
    username: str
    password: SecretStr


class AuthenticatedUser(BaseModel):
    user_id: int
    username: str


class LoginResponse(BaseModel):
    access_token: str
    user: AuthenticatedUser
