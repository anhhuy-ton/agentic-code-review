from importlib.metadata import version as package_version

import typer
from pydantic import ValidationError

from agentic_code_review.config import Settings

app = typer.Typer(help="Agentic Code Review.", no_args_is_help=True)


def load_settings() -> Settings:
    try:
        return Settings()
    except ValidationError as error:
        for item in error.errors():
            name = "ACR_" + str(item["loc"][0]).upper()
            typer.echo(f"{name}: {item['msg']}", err=True)
        raise typer.Exit(code=1) from error


@app.command()
def version() -> None:
    """Show the installed version."""
    typer.echo(package_version("agentic-code-review"))


@app.command()
def check_config() -> None:
    """Load the settings and print them with secrets hidden."""
    typer.echo(repr(load_settings()))
