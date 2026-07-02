"""Account request schemas."""

from typing import Optional
from pydantic import Field

from core.http.schemas import BaseSchema
from src.constants import LIMIT_NAME, LIMIT_PASSWORD, LIMIT_USERNAME


class LoginRequest(BaseSchema):
    username: str = Field(..., max_length=LIMIT_USERNAME)
    password: str = Field(..., max_length=LIMIT_PASSWORD)


class CreateAccountRequest(BaseSchema):
    role: str = Field(..., max_length=20)
    name: str = Field(..., max_length=LIMIT_NAME)
    username: str = Field(..., max_length=LIMIT_USERNAME)
    password: str = Field(..., max_length=LIMIT_PASSWORD)


class UpdateAccountRequest(BaseSchema):
    name: Optional[str] = Field(default=None, max_length=LIMIT_NAME)
    username: Optional[str] = Field(default=None, max_length=LIMIT_USERNAME)
    password: Optional[str] = Field(default=None, max_length=LIMIT_PASSWORD)
