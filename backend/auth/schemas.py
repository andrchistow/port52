import re

from pydantic import BaseModel, Field, field_validator

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class RegisterIn(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=10, max_length=200)
    display_name: str = Field(min_length=1, max_length=80)
    timezone: str = Field(default="Europe/Moscow", max_length=64)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        value = value.strip().lower()
        if not EMAIL_RE.match(value):
            raise ValueError("Некорректный email")
        return value

    @field_validator("display_name", "timezone")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return value.strip()


class LoginIn(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=1, max_length=200)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class ProfileIn(BaseModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=80)
    timezone: str | None = Field(default=None, max_length=64)


class UserOut(BaseModel):
    id: str
    email: str
    display_name: str
    role: str
    timezone: str


class AuthOut(BaseModel):
    user: UserOut
    access_token: str
    token_type: str = "Bearer"
    expires_at: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "Bearer"
    expires_at: str
