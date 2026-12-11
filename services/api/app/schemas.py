from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints
from typing import Annotated


Password = Annotated[str, StringConstraints(min_length=8, max_length=128, strip_whitespace=False)]


class RegisterRequest(BaseModel):
    email: EmailStr
    password: Password
    display_name: str = Field(default="", max_length=120)


class LoginRequest(BaseModel):
    email: EmailStr
    password: Password


class ProfileUpdate(BaseModel):
    display_name: str = Field(min_length=1, max_length=120)
    learning_goal: str = Field(default="", max_length=500)
    timezone: str = Field(default="UTC", min_length=1, max_length=80)


class ProfileRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    display_name: str
    learning_goal: str
    timezone: str


class UserRead(BaseModel):
    id: int
    email: EmailStr
    created_at: datetime
    profile: ProfileRead
