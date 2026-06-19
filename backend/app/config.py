import os
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


def resolve_env_file() -> Path:
    configured_path = os.environ.get("GAMEWEB_ENV_FILE")
    env_path = Path(configured_path) if configured_path else _default_env_file()
    if not env_path.is_absolute():
        env_path = Path.cwd() / env_path
    return env_path


def _default_env_file() -> Path:
    return Path(__file__).resolve().parents[1] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore", env_file_encoding="utf-8")

    database_url: str = "sqlite:///./data/gameweb.db"
    jwt_secret: str = "change-me"
    jwt_expire_minutes: int = 1440
    storage_root: str = "./storage"
    public_asset_base_url: str = "http://localhost:8000/assets"
    generation_target: str = "html5"
    generation_mode: str = "template"
    generation_max_repair_attempts: int = 2
    generation_max_html_bytes: int = 500_000
    generation_qa_runtime_check: bool = False
    generation_allow_external_network: bool = False
    object_storage_provider: str = "local"
    object_storage_bucket: str = "gameweb"
    object_storage_public_base_url: str = ""
    object_storage_endpoint_url: str = ""
    object_storage_region: str = "us-east-1"
    object_storage_access_key_id: str = ""
    object_storage_secret_access_key: str = ""
    frontend_origin: str = "http://localhost:5173"
    llm_provider: str = "mock"
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"
    llm_api_key: str = ""
    max_asset_upload_bytes: int = 10 * 1024 * 1024
    allowed_asset_content_types: str = "image/png,image/jpeg,image/gif,image/svg+xml,image/webp,video/mp4,video/webm,text/plain,application/json"

    def __init__(self, **values):
        super().__init__(_env_file=resolve_env_file(), **values)


settings = Settings()
