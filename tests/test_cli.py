from importlib.metadata import version

import pytest
from typer.testing import CliRunner

from agentic_code_review.cli import app

runner = CliRunner()


@pytest.fixture(autouse=True)
def clean_env(monkeypatch, tmp_path):
    for name in ("DATABASE_URL", "QDRANT_URL", "LLM_MODEL", "LLM_API_KEY"):
        monkeypatch.delenv(f"ACR_{name}", raising=False)
    # Settings reads .env from the current directory, so leave the repository.
    monkeypatch.chdir(tmp_path)


def test_help_works_without_configuration():
    result = runner.invoke(app, ["--help"])

    assert result.exit_code == 0
    assert "check-config" in result.output


def test_version_works_without_configuration():
    result = runner.invoke(app, ["version"])

    assert result.exit_code == 0
    assert result.output.strip() == version("agentic-code-review")


def test_check_config_names_missing_setting():
    result = runner.invoke(app, ["check-config"])

    assert result.exit_code == 1
    assert result.stderr.strip() == "ACR_DATABASE_URL: Field required"
    assert result.stdout == ""


def test_check_config_hides_secrets(monkeypatch):
    monkeypatch.setenv("ACR_DATABASE_URL", "postgresql://acr:db-password@localhost:5432/acr")
    monkeypatch.setenv("ACR_LLM_API_KEY", "llm-secret")

    result = runner.invoke(app, ["check-config"])

    assert result.exit_code == 0
    assert "http://localhost:6333" in result.output
    assert "db-password" not in result.output
    assert "llm-secret" not in result.output
