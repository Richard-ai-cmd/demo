from datetime import datetime
import json
from typing import Any

from pydantic import BaseModel, EmailStr, field_validator


class HealthResponse(BaseModel):
    status: str


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    display_name: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: str
    email: str
    display_name: str
    avatar_url: str | None = None
    provider: str
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class GameListItem(BaseModel):
    id: str
    title: str
    description: str
    source_prompt: str | None = None
    author_name: str
    author_id: str
    cover_url: str
    play_url: str
    tags: list[str]
    status: str
    play_count: int
    like_count: int = 0
    favorite_count: int = 0
    liked: bool = False
    favorited: bool = False
    published_at: datetime | None


class GameListResponse(BaseModel):
    items: list[GameListItem]


class TagListResponse(BaseModel):
    items: list[str]


class GameDetailResponse(GameListItem):
    manifest_url: str
    is_owner: bool = False


class GenerationTaskCreate(BaseModel):
    prompt: str
    title: str
    tags: list[str] = []
    asset_ids: list[str] = []
    difficulty: str | None = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Title is required.")
        return cleaned


class GenerationTaskResponse(BaseModel):
    id: str
    prompt: str
    status: str
    status_message: str | None = None
    progress: int
    logs: str
    artifact_manifest: dict[str, Any] = {}
    result_game_id: str | None = None
    publication_status: str | None = None
    error_message: str | None = None

    model_config = {"from_attributes": True}

    @field_validator("artifact_manifest", mode="before")
    @classmethod
    def parse_artifact_manifest(cls, value: Any) -> dict[str, Any]:
        if isinstance(value, dict):
            return value
        if isinstance(value, str) and value.strip():
            try:
                parsed = json.loads(value)
                return parsed if isinstance(parsed, dict) else {}
            except json.JSONDecodeError:
                return {}
        return {}



class GenerationTaskListResponse(BaseModel):
    items: list[GenerationTaskResponse]
