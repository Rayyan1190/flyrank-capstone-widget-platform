# Build Log

## Phase 2 — Hardened submission path

**Where AI helped**

Claude Code built the layered auth (JWT issuing, bcrypt hashing), the public submission endpoint (body size cap, honeypot check, per widget type Pydantic validation), CORS split across two mounted ASGI apps, Redis backed rate limiting via slowapi, the two provider geo enrichment fallback chain, and the Mailpit confirmation email side effect, all following the architecture locked in during the design phase. It also wrote the automated test suite covering tenant isolation, CORS preflight, rate limit bursts, honeypot behavior, geo fallback, and the email failure path.

**Where AI was wrong, and what got corrected**

- First pass pinned `passlib[bcrypt]` without pinning `bcrypt` itself, the latest `bcrypt` (4.1+) removed an attribute passlib's version check reads, which surfaced as a confusing "password cannot be longer than 72 bytes" error instead of the real cause. Fixed by pinning `bcrypt==4.0.1`.
- Tests failed with a "different event loop" error on the second async test. First fix attempt set `asyncio_default_fixture_loop_scope = session` in pytest.ini, which was not enough. Second attempt added `asyncio_default_test_loop_scope`, which is not a real config key in the installed pytest-asyncio version and was silently ignored (with a warning). The actual fix was switching the SQLAlchemy engine to `NullPool` so no pooled connection ever outlives a single request, regardless of which event loop is running.
- Caught before running: the first draft of `main.py` mounted the CORS enabled public sub app at `"/"` before the `/health` route was defined below it in the file, which would have made the catch all mount swallow `/health` requests since Starlette matches routes in registration order. Reordered so specific routes register first and the mount is last.

**What the user did**

Designed the API and the embed flow diagram, wrote the widget CRUD APIs, and chose the architecture (Python/FastAPI, Postgres, JWT, Redis rate limiting, Mailpit, two widget types, honeypot as a raw pre validation check) through a guided question and answer session before any code was written. Ran every docker, alembic, and pytest command locally and reported back real output at each step, rather than letting AI execute them directly. Git init, commits, and pushes are being done by the user, not AI.