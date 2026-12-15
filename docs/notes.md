# Notes

A few lines after each component of the [plan](plan.md): what was decided, what
was measured and what was surprising.

## 1. Project base

**Decided**

- The database URL is a `SecretStr`, like the LLM key, because it contains a
  password.
- Only `ACR_DATABASE_URL` is required. The LLM settings are optional, because
  only reviews need them.
- Settings are loaded by the commands that need them, not on import. `acr --help`
  and `acr version` work without any configuration.
- GitHub Actions are pinned to a commit SHA, and the workflow can only read the
  repository.

**Measured**

- CI takes about 15 seconds. There are 9 tests.

**Surprising**

- Pydantic reports a missing setting as `database_url`, without the `ACR_` prefix.
  The CLI adds it, so that the message shows the name to set.
- `.env` is read from the current directory. The CLI tests run in a temporary
  directory, otherwise they would use the developer's own `.env`.
