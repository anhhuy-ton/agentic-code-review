from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="ACR_", env_file=".env", extra="ignore", hide_input_in_errors=True
    )

    database_url: SecretStr
    qdrant_url: str = "http://localhost:6333"
    llm_model: str | None = None
    llm_api_key: SecretStr | None = None
