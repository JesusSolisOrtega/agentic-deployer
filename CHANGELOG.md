# Changelog

All notable changes to this project are documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- `docs/` with architecture, configuration, evaluation, development and extension
  guides, and architecture decision records.

### Changed
- The README presents the project as a product; details live in `docs/`.
- The package is named `agentic-deployer` in `pyproject.toml`.
- Screenshots are captured into `docs/img/`.
- Supported ranges include openai 3, pytest 9, pytest-cov 7 and mypy 2.
- Dependabot leaves `requirements-lock.txt` untouched and only changes
  `requirements.txt` when a release falls outside the supported range.

### Removed
- The thesis and its tooling (index page script, `test_mutmut.ini`) from the main
  branch. They remain in the `v1.0.0` and `tfm-submission` tags.

## [1.0.0] - 2026-12-13

Revised and extended version of the system and thesis originally submitted as a
Master's thesis (tag `tfm-submission`). This release freezes the code, the
evaluation data and the exact environment (`requirements-lock.txt`) behind
every result reported in the thesis.

### Added
- Service-specific MCP tool catalog: image, port and resources are fixed by the
  catalog, never chosen by the model.
- MCP client with stdio transport by default and Streamable HTTP transport
  protected with OAuth 2.1 (RFC 9728 protected resource metadata).
- Deterministic grounding of agent replies: no registration or request ID can
  be claimed unless a tool returned it.
- Validator rules for DNS-1123 service names and pinned image versions.
- SQLite persistence, researcher status endpoint (`GET /hitl/status/{id}`) and
  complete Deployment + Service + Ingress manifests.
- New HITL operations dashboard and request tracking panel in the chat.
- Production metamorphic test battery (six relations against the full system)
  and results for 21 models.
- Reproducible multi-model functional evaluation (8 scenarios × 3 repetitions)
  with results for 24 local and cloud models, plus a 20-repetition prompt
  injection study.
- Automatic screenshots of the running system and regenerated case studies.
- Script to update the thesis index page numbers from the exported PDF.
- Continuous integration (ruff, mypy, pytest with coverage threshold, Playwright
  E2E) and Dependabot.
- `requirements-lock.txt` with the exact evaluation environment,
  `CITATION.cff` and this changelog.

### Changed
- Python 3.12 is the minimum supported version.
- The thesis (Spanish and English) extends the experimental evaluation,
  conclusions, bibliography (53 references) and indices.

## [tfm-submission] - 2026-11-13

Version submitted as the Master's thesis at the University of Seville.

[Unreleased]: https://github.com/JesusSolisOrtega/agentic-deployer/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/JesusSolisOrtega/agentic-deployer/compare/tfm-submission...v1.0.0
[tfm-submission]: https://github.com/JesusSolisOrtega/agentic-deployer/releases/tag/tfm-submission
