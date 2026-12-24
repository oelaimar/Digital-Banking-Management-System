# Digital Banking Management System (DBMS)

Back-end API for **FinBank Solutions**: client and manager management, bank accounts, deposits, withdrawals and transfers, a banking assistant powered by an LLM, and an audit trail of sensitive actions.

**Stack:** Python 3.12, FastAPI, Pydantic 2, SQLAlchemy 2, PostgreSQL 17, Alembic, Docker, uv, pytest.

---

## Quick start

Requirements: Docker and Docker Compose.

```bash
# 1. Configuration (never commit .env)
cp .env.example .env     # then set JWT_SECRET_KEY and, for the assistant, LLM_API_KEY

# 2. Start the database and the API (development mode, hot reload)
docker compose up -d --build
```

The API starts after the database is healthy and **applies the Alembic migrations by itself** (tables and the three roles). It is available at <http://localhost:8000>, with Swagger at <http://localhost:8000/docs> and a health check at `GET /health`.

### Demo data

```bash
docker compose exec -T -e DEMO_PASSWORD='choose-a-password' api python -m app.scripts.seed_demo
```

Without `DEMO_PASSWORD`, the script asks for the password through a hidden prompt (use `exec` without `-T` then). It is idempotent: existing users are skipped, so a rerun never changes a password.

| User | Role | Note |
|------|------|------|
| admin@email.com | ADMIN | full access |
| karim@email.com | MANAGER | manager of Sara |
| nadia@email.com | MANAGER | no clients assigned |
| sara@email.com | CLIENT | assigned to Karim |
| omar@email.com | CLIENT | not assigned |

To create only an administrator: `make admin` (reads `ADMIN_EMAIL` and `ADMIN_PASSWORD`, or asks for the password).

### First requests

```bash
# Log in: returns an access token and a refresh token
curl -s -X POST localhost:8000/auth/login -H 'Content-Type: application/json' \
  -d '{"email":"sara@email.com","password":"choose-a-password"}'

# Use the access token on every other route
curl -s localhost:8000/accounts -H "Authorization: Bearer <access_token>"
```

---

## Authentication and authorization

- Users log in with **email and password** (bcrypt hashes, never stored in clear).
- `POST /auth/login` returns an **access token** (15 minutes) and a **refresh token** (7 days). `POST /auth/refresh` exchanges a valid refresh token for a new pair. Lifetimes, algorithm and secret come from `.env`.
- Tokens are JWT (HS256) with the claims `sub`, `type`, `role` (access only), `iat` and `exp`. The `type` claim stops a refresh token from being used as an access token and the reverse.
- The user is reloaded from the database on every request, so **blocking a user takes effect immediately**: a blocked user gets `403 USER_BLOCKED` on protected routes and cannot renew tokens.

### Roles

| Role | Can do |
|------|--------|
| CLIENT | deposits, withdrawals and transfers on their own accounts; read their own data |
| MANAGER | create, block and unblock accounts; read their assigned clients |
| ADMIN | create clients and managers; manage assignments |
| all roles | use the banking assistant |

**IDOR protection:** a client only reaches their own accounts, and a manager only their assigned clients. Access to someone else's resource is refused.

### Errors

Errors share one JSON shape, `{"code": "...", "message": "..."}`. Authentication failures return `401` (`INVALID_CREDENTIALS`, `MISSING_TOKEN`, `INVALID_TOKEN`, `TOKEN_EXPIRED`, `WRONG_TOKEN_TYPE`) with a `WWW-Authenticate: Bearer` header; permission failures return `403` (`FORBIDDEN`, `USER_BLOCKED`).

### Business rules

Withdrawal limits depend on the account type (only withdrawals count toward the daily total):

| Account type | Per withdrawal | Per day |
|--------------|----------------|---------|
| CURRENT | 2000 | 5000 |
| SAVINGS | 500 | 1000 |

---

## Banking assistant

`POST /assistant/chat` (any authenticated role) answers questions about the platform and about banking in general.

```bash
curl -s -X POST localhost:8000/assistant/chat \
  -H "Authorization: Bearer <access_token>" -H 'Content-Type: application/json' \
  -d '{"message": "What are the withdrawal limits?"}'
```

- It calls an **external LLM** through an OpenAI-compatible API. The default provider is **Groq** (free key at <https://console.groq.com/keys>), model `openai/gpt-oss-20b`.
- A **system prompt** built from the real platform rules (limits, account types, roles) keeps the answers inside the banking scope; other topics get a fixed refusal.
- Temperature, top_p, maximum tokens, timeout and reasoning effort are settings in `.env` (`LLM_*`).
- Provider failures are translated into clear errors: `503 ASSISTANT_NOT_CONFIGURED` (no key), `504 ASSISTANT_TIMEOUT`, `502 ASSISTANT_PROVIDER_AUTH`, `503 ASSISTANT_RATE_LIMITED`, `502 ASSISTANT_UNAVAILABLE`.
- The assistant has no tools and no access to the database. It cannot read or change anyone's accounts.
- The key lives only in `.env`. Every developer creates their own.

---

## Architecture

A modular monolith organised by feature. Each feature follows the same layers:

```
Router  ->  Service (abstract contract + implementation)  ->  Repository  ->  Database
```

- **Dependency injection** through FastAPI `Depends`: routers depend on abstract service contracts, never on implementations.
- Services own the transaction (`commit`/`rollback`); repositories only `flush`.
- Business rules live in services; routers only translate HTTP.
- The assistant sits behind a provider abstraction (`LLMClient`), so changing provider means adding one class.

```
app/
  auth/  users/  accounts/  assignments/  transactions/  assistant/
  core/      configuration, database, security, shared exceptions
  scripts/   create_admin.py, seed_demo.py
tests/       unit and integration tests
docs/        Class_diagram.puml
```

---

## Tests

```bash
make test            # whole suite
make cov             # suite with a coverage table
make cov-branch      # with branch coverage
make cov-html        # HTML report in htmlcov/
make test-file F=tests/test_assistant_api.py
make test-k K=refresh
```

- **Unit tests** exercise services with `unittest.mock` (repositories and the LLM client are mocked).
- **Integration tests** use FastAPI's `TestClient` on an in-memory SQLite database. The test configuration forces `DATABASE_URL=sqlite://` and an empty LLM key, so tests never touch the real database or call the provider.
- Current state: **223 tests, 99% line coverage**. The only uncovered lines are the real PostgreSQL session in `app/core/database.py`.

---

## Docker

| File | Purpose |
|------|---------|
| `docker-compose.yaml` | production-like base: network `dbms-net`, volume `pgdata`, healthchecks, no database port published |
| `docker-compose.override.yaml` | development only, loaded automatically: source bind mount, hot reload, database on port 5433 |

```bash
make up          # development (base + override)
make prod-up     # production-like (base file only)
```

- The image runs as an **unprivileged user** and applies the migrations before starting the server.
- The database has a `pg_isready` healthcheck; the API starts only when it is healthy and has its own `/health` check.
- Data survives `docker compose down`; only `down -v` deletes the volume.
- Clean start check: `docker compose -f docker-compose.yaml down -v`, then `up -d --build` creates every table from nothing.

---

## Make commands

Run `make help` for the full list: `up`, `down`, `restart`, `logs`, `ps`, `test`, `cov`, `migrate`, `migration M="message"`, `admin`, `prod-up`, `prod-down`, `chown`.

---

## Known limits

- Refresh tokens are stateless: a rotated refresh token stays valid until it expires. Individual revocation would need a stored token identifier.
- Tests run on SQLite while production runs on PostgreSQL; row locking and decimal precision were verified manually on PostgreSQL.
- LLM answers are constrained by the prompt but can never be guaranteed free of mistakes.
- The container still contains the development dependencies, and migrations run at start, which suits a single instance.