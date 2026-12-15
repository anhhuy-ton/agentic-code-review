import pytest
from pydantic import ValidationError

from agentic_code_review.config import Settings

DATABASE_URL = "postgresql://acr:db-password@localhost:5432/acr"


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for name in ("DATABASE_URL", "QDRANT_URL", "LLM_MODEL", "LLM_API_KEY"):
        monkeypatch.delenv(f"ACR_{name}", raising=False)


def test_missing_database_url_is_named():
    with pytest.raises(ValidationError, match="database_url"):
        Settings(_env_file=None)


def test_only_database_url_is_required(monkeypatch):
    monkeypatch.setenv("ACR_DATABASE_URL", DATABASE_URL)

    settings = Settings(_env_file=None)

    assert settings.database_url.get_secret_value() == DATABASE_URL
    assert settings.qdrant_url == "http://localhost:6333"
    assert settings.llm_model is None
    assert settings.llm_api_key is None


def test_settings_are_read_from_env_file(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text(f"ACR_DATABASE_URL={DATABASE_URL}\nACR_LLM_MODEL=some-model\n")

    settings = Settings(_env_file=env_file)

    assert settings.database_url.get_secret_value() == DATABASE_URL
    assert settings.llm_model == "some-model"


def test_secrets_are_hidden_when_printed(monkeypatch):
    monkeypatch.setenv("ACR_DATABASE_URL", DATABASE_URL)
    monkeypatch.setenv("ACR_LLM_API_KEY", "llm-secret")

    settings = Settings(_env_file=None)

    assert settings.llm_api_key.get_secret_value() == "llm-secret"
    for printed in (str(settings), repr(settings)):
        assert "llm-secret" not in printed
        assert "db-password" not in printed
