from pathlib import Path

from app.config import Settings, resolve_env_file


CONFIG_ENV_KEYS = [
    "FRONTEND_ORIGIN",
    "GENERATION_TARGET",
    "GENERATION_MODE",
    "GENERATION_MAX_REPAIR_ATTEMPTS",
    "GENERATION_MAX_HTML_BYTES",
    "GENERATION_QA_RUNTIME_CHECK",
    "GENERATION_ALLOW_EXTERNAL_NETWORK",
    "LLM_PROVIDER",
    "LLM_BASE_URL",
    "LLM_MODEL",
    "LLM_API_KEY",
    "STORAGE_ROOT",
    "PUBLIC_ASSET_BASE_URL",
    "OBJECT_STORAGE_PROVIDER",
    "OBJECT_STORAGE_BUCKET",
    "OBJECT_STORAGE_PUBLIC_BASE_URL",
    "OBJECT_STORAGE_ENDPOINT_URL",
    "OBJECT_STORAGE_REGION",
    "OBJECT_STORAGE_ACCESS_KEY_ID",
    "OBJECT_STORAGE_SECRET_ACCESS_KEY",
    "GAMEWEB_ENV_FILE",
]


def test_settings_load_llm_and_storage_from_env_file(monkeypatch):
    for key in CONFIG_ENV_KEYS:
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("GAMEWEB_ENV_FILE", "tests/fixtures/gameweb-full.env")

    settings = Settings()

    assert settings.frontend_origin == "http://frontend.test"
    assert settings.generation_target == "html5"
    assert settings.generation_mode == "multi-agent"
    assert settings.generation_max_repair_attempts == 3
    assert settings.generation_max_html_bytes == 250000
    assert settings.generation_qa_runtime_check is False
    assert settings.generation_allow_external_network is False
    assert settings.llm_provider == "openai-compatible"
    assert settings.llm_base_url == "https://llm.example.com/v1"
    assert settings.llm_model == "game-model"
    assert settings.llm_api_key == "file-key"
    assert settings.storage_root == "./object-cache"
    assert settings.public_asset_base_url == "https://cdn.example.com/assets"
    assert settings.object_storage_provider == "minio"
    assert settings.object_storage_bucket == "game-bucket"
    assert settings.object_storage_public_base_url == "https://cdn.example.com/game-bucket"
    assert settings.object_storage_endpoint_url == "https://minio.example.com"
    assert settings.object_storage_region == "ap-east-1"
    assert settings.object_storage_access_key_id == "file-access"
    assert settings.object_storage_secret_access_key == "file-secret"


def test_environment_variables_override_env_file(monkeypatch):
    monkeypatch.setenv("GAMEWEB_ENV_FILE", "tests/fixtures/gameweb-env.env")
    monkeypatch.setenv("LLM_API_KEY", "env-key")
    monkeypatch.setenv("OBJECT_STORAGE_BUCKET", "env-bucket")

    settings = Settings()

    assert settings.llm_api_key == "env-key"
    assert settings.object_storage_bucket == "env-bucket"


def test_default_env_file_path_is_backend_env(monkeypatch):
    monkeypatch.delenv("GAMEWEB_ENV_FILE", raising=False)

    assert resolve_env_file() == Path(__file__).resolve().parents[1] / ".env"
