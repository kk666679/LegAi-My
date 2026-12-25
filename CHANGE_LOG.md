# Changelog

All notable changes to this project should be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project follows semantic versioning where practical.

## [Unreleased]

### Added
- Root project governance and community health documents (`CODE_OF_CONDUCT.md`, `SECURITY.md`, `CONTRIBUTING.md`, `SUPPORT.md`, `GOVERNANCE.md`, `MAINTAINERS.md`, `AUTHORS.md`).
- README Mermaid diagrams for architecture, request flow, agent workflow, and repository structure.

### Changed
- README refreshed to reflect the current repository structure and implementation details.

## [1.2.2] - 2026-12-25

### Notes
- Current package version declared in `package.json`.
- Repository includes the LAW MATE Next.js application, Prisma schema, BullMQ worker processes, OpenClaw configuration, and FastAPI plugin backend.

### Documented Capabilities (current codebase)
- Next.js 16 + React 19 frontend with legal workspace routes under `app/legai/`.
- FastAPI backend plugin (`backend/plugin`) with REST v1 routes and health/metrics endpoints.
- PostgreSQL + pgVector data model defined in `prisma/schema.prisma`.
- BullMQ worker suite in `workers/` for retrieval, analysis, drafting, validation, audit, orchestration, privacy, debate, monitoring, indexing, testing, sandbox, and AI developer tasks.
- HITL-oriented agent control, audit, and governance concepts documented in `AGENTS.md` and product routes.

## [1.0.0] - Initial Public Baseline

### Added
- Initial LAW MATE platform baseline.
- Core legal AI workspace, backend integration, and project documentation foundation.

[Unreleased]: https://github.com/kk666679/Legai-My/compare/main...HEAD
[1.2.2]: https://github.com/kk666679/Legai-My/releases
[1.0.0]: https://github.com/kk666679/Legai-My/releases
