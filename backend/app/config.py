from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite:///./data/gameweb.db"
    jwt_secret: str = "change-me"
    jwt_expire_minutes: int = 1440
    storage_root: str = "./storage"
    public_asset_base_url: str = "http://localhost:8000/assets"
    frontend_origin: str = "http://localhost:5173"
    llm_provider: str = "mock"
    llm_api_key: str = ""


settings = Settings()
