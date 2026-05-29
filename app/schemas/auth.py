"""Authentication schemas."""

from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    username: str = Field(min_length=2, max_length=50)
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    favorite_ip: str | None = Field(default=None, max_length=100)
    circle: str | None = Field(default=None, max_length=100)
    initial_keywords: list[str] = Field(default_factory=list, max_length=3)


class LoginRequest(BaseModel):
    account: str = Field(min_length=1, max_length=255)
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str
    username: str
