from datetime import datetime

from pydantic import BaseModel, EmailStr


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
    author_name: str
    cover_url: str
    play_url: str
    tags: list[str]
    play_count: int
    published_at: datetime | None


class GameListResponse(BaseModel):
    items: list[GameListItem]


class GameDetailResponse(GameListItem):
    manifest_url: str
    like_count: int
    favorite_count: int
    liked: bool = False
    favorited: bool = False


class GenerationTaskCreate(BaseModel):
    prompt: str
    title: str | None = None
    tags: list[str] = []
    asset_ids: list[str] = []
    difficulty: str | None = None


class GenerationTaskResponse(BaseModel):
    id: str
    prompt: str
    status: str
    progress: int
    logs: str
    result_game_id: str | None = None
    error_message: str | None = None

    model_config = {"from_attributes": True}
