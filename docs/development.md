# Development

## Setup

Python 3.12 or later on Linux or macOS (Windows through WSL2).

```bash
./scripts/install.sh          # virtual environment, dependencies, Chromium, .env
```

or by hand:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt     # supported ranges
playwright install chromium
cp .env.example .env
```

`requirements.txt` declares the supported version ranges and is what CI installs.
`requirements-lock.txt` pins the exact environment of the v1.0.0 evaluation; install it
only to reproduce those results.

## Running locally

```bash
uvicorn app.infrastructure.main:app --reload                  # backend + dashboard on :8000
streamlit run app/agent_layer/chat_app.py                     # chat on :8501 (fake engine)
LLM_PROVIDER=ollama streamlit run app/agent_layer/chat_app.py # chat with the local model
```

Inspect the MCP server with the official inspector:

```bash
npx @modelcontextprotocol/inspector .venv/bin/python -m app.agent_layer.mcp_server
```

## Tests

| Command | What it runs |
|---|---|
| `./scripts/run_tests_only.sh` | Unit, integration, property-based and scripted metamorphic tests (`app/tests`, ~240 tests, ~15 s) |
| `pytest --cov=app` | The same plus `tests/`, with coverage (the build fails under 80%) |
| `pytest tests/test_ui.py` | Playwright end-to-end tests of the dashboard; needs the backend on :8000 |
| `./scripts/run_tests.sh` | Full pipeline: ruff, mypy, E2E, tests with coverage, mutation testing, Locust load test |

Test layers:

- **Property-based** (Hypothesis): around 700 generated intents per run against the
  security validator.
- **Mutation** (mutmut, configured in `setup.cfg`): mutants of `app/application/` and
  `app/domain/`. The v1.0.0 run kills 105 of 105.
- **Metamorphic**: scripted by default; with `RUN_REAL_LLM=true` they run against a real
  model (see [Evaluation](evaluation.md)).
- **MCP transports**: integration tests start the real server as a separate process over
  stdio and HTTP, including the OAuth `401`/`403` paths.
- **End-to-end** (Playwright): the operator flow through the dashboard.
- **Load** (Locust): `scripts/locustfile.py` against the API.

## Quality gates

```bash
ruff check .
mypy app
```

Both run in CI and must be clean. Ruff targets Python 3.12 and mypy uses
`python_version = "3.12"` (`pyproject.toml`).

## Continuous integration

`.github/workflows/ci.yml` runs on pushes to `main` and on every pull request:

1. **Lint and type checks:** ruff and mypy.
2. **Tests:** pytest with coverage; the XML report is uploaded as an artifact.
3. **Dashboard end-to-end:** starts the backend with a temporary database and runs the
   Playwright tests (after the tests job passes).

Dependabot proposes monthly, grouped updates for pip dependencies and GitHub Actions.
Major versions are reviewed one by one.

## Screenshots

`scripts/capture_screenshots.py` starts a throwaway backend and the chat, asks the agent
for a congress website through the real page, and saves `docs/img/chat_hitl_notification.png`
and `docs/img/dashboard_hitl.png`. It needs Ollama and Chromium.

## Cleaning up

```bash
./scripts/clean.sh     # caches, coverage reports and mutation artifacts
```

## Conventions

- Code, comments, commit messages and documentation in English. The user-facing texts of
  the chat and the dashboard are in Spanish, as are `README.es.md` and the Spanish
  documentation of `demos/`.
- Commit messages follow [Conventional Commits](https://www.conventionalcommits.org/).
- Changes are recorded in [`CHANGELOG.md`](../CHANGELOG.md) under *Unreleased* and
  versions follow [Semantic Versioning](https://semver.org/).

## Releases

1. Move the *Unreleased* entries of the changelog to a new version section.
2. Update `version` in `pyproject.toml` and `CITATION.cff`.
3. Tag the commit (`git tag -a vX.Y.Z`), push the tag and publish the GitHub release.
