# Testing

| Layer | Tool | Must cover |
|---|---|---|
| Domain rules | Pytest | pricing, consumption, compatibility, capacity, events (seeded) |
| Services and API | Pytest on real PostgreSQL | ledger, idempotency, concurrent accept, purchase replay, authorisation |
| Economy balance | Pytest simulation | no soft-lock, profit ranges over many seeds |
| Components | Vitest | waybill, money formatting, RTL |
| End to end | Playwright, mobile viewport | register → deliver → ledger → re-login |
| PWA | Playwright + manual | install, offline fallback, update |
| Android | GitHub Actions build + manual device | back button, offline, billing |

SQLite is not used for tests: locking and constraints differ.

Negotiation scenarios NT-01 to NT-19 are in NEGOTIATION_SYSTEM.md.

## Where tests can run
- Claude's sandbox: Python 3.12, Node 22, PostgreSQL 16 installable. Backend and web tests can run there. Node 22 is too old for Capacitor 9.
- Claude's sandbox has no Android SDK and could not reach Google's or Myket's Maven hosts. Android builds need GitHub Actions or your machine.
- Device and real billing tests can only be done by you.

## Results to date
FND-01, 2026-12-23, Claude sandbox (Python 3.12.3, Django 5.2.20, PostgreSQL 16):

| Check | Result |
|---|---|
| pytest | 12 passed |
| ruff lint and format | passed |
| `check --deploy --fail-level WARNING` | no issues, 2 checks silenced (HSTS subdomains and preload) |
| `makemigrations --check` | no changes |
| live server, database stopped and restarted | 200, 503, 200 |
| actionlint on workflow | passed |
| pip-audit | no known vulnerabilities |
| GitHub Actions run | **not run** |
| Docker Compose | **not run** (YAML parses only) |
