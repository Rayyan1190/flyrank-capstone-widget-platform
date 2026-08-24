# Build Log

## Phase 2: Hardened submission path

**Where AI helped**

AI built the layered auth (JWT issuing, bcrypt hashing), the public submission endpoint (body size cap, honeypot check, per widget type Pydantic validation), CORS split across two mounted ASGI apps, Redis backed rate limiting via slowapi, the two provider geo enrichment fallback chain, and the Mailpit confirmation email side effect, all following the architecture locked in during the design phase. It also wrote the automated test suite covering tenant isolation, CORS preflight, rate limit bursts, honeypot behavior, geo fallback, and the email failure path.

**Where AI was wrong, and what got corrected**

- First pass pinned `passlib[bcrypt]` without pinning `bcrypt` itself, the latest `bcrypt` (4.1+) removed an attribute passlib's version check reads, which surfaced as a confusing "password cannot be longer than 72 bytes" error instead of the real cause. Fixed by pinning `bcrypt==4.0.1`.
- Tests failed with a "different event loop" error on the second async test. First fix attempt set `asyncio_default_fixture_loop_scope = session` in pytest.ini, which was not enough. Second attempt added `asyncio_default_test_loop_scope`, which is not a real config key in the installed pytest-asyncio version and was silently ignored (with a warning). The actual fix was switching the SQLAlchemy engine to `NullPool` so no pooled connection ever outlives a single request, regardless of which event loop is running.
- Caught before running: the first draft of `main.py` mounted the CORS enabled public sub app at `"/"` before the `/health` route was defined below it in the file, which would have made the catch all mount swallow `/health` requests since Starlette matches routes in registration order. Reordered so specific routes register first and the mount is last.

**What the user did**

I designed the API and the embed flow diagram, wrote the widget CRUD APIs, and chose the architecture (Python/FastAPI, Postgres, JWT, Redis rate limiting, Mailpit, two widget types, honeypot as a raw pre validation check) through a guided question and answer session before any code was written. Ran every docker, alembic, and pytest command locally and reported back real output at each step, rather than letting AI execute them directly. Git init, commits, and pushes are being done by the user, not AI.

## Phase 3: Delivery, dashboard & proof

**Where AI helped**

AI built widget.js delivery with a long immutable cache header, the public config endpoint with a short cache header, the customer site test page and its docker service, and the automated test suite covering all of it, including the end to end test chaining every call the widget script itself makes. AI also did the complex integration work of wiring the new delivery and dashboard routers into the existing two app CORS split without disturbing the owner/public route separation.

**Where AI was wrong, and what got corrected**

Nothing broke during this phase's build, everything passed on first run against the already established test and docker setup from Phase 2.

**What the user did**

I wrote the dashboard API (`/dashboard/submissions` pagination and `/dashboard/stats` aggregation). Verified the widget rendering live in a real browser on the second origin customer site and confirmed the submission landed with a real Mailpit confirmation email, not just a passing test.

## Phase 4: Demo prep, full manual re-read, and gap fixes

**Where AI helped**

AI re read the full capstone manual end to end against the built system and found two gaps against the program's shared requirements that were not part of this capstone's own checklist: no background job for the email side effect, and no idempotency on the submission endpoint. It wrote the demo script and did the complex integration work of implementing both fixes: moving the confirmation email to a FastAPI background task with retries and a logged failure alert, and wiring a database level unique constraint backed idempotency key into the existing submission flow without breaking validation, geo enrichment, or the honeypot check already in place there.

**Where AI was wrong, and what got corrected**

- Adding the new idempotency tests pushed the shared test client's request count past the rate limit within a single pytest session, since every test that did not build its own custom IP client was silently sharing the same simulated IP and the same Redis backed limiter state. Fixed by giving every test a unique simulated client IP by default.
- A demo script draft used `-SkipHttpErrorCheck`, a PowerShell 7 only flag that does not exist in the user's actual Windows PowerShell 5.1 environment and would have failed mid demo. Fixed by switching to a try/catch pattern that works in 5.1.
- FastAPI's `HTTPBearer` returns 403 by default when a request has no Authorization header at all, which is the wrong code, 401 is correct for "never authenticated," 403 is for "authenticated but not permitted." This was not caught by AI's own tests, it was found by the user manually testing every endpoint through Swagger UI and the browser console. Fixed with `auto_error=False` and an explicit 401 raised for the missing token case.

**What the user did**

I wrote the seed script. Personally tested every single API endpoint through Swagger UI and the browser console end to end, and in doing so found the 403 versus 401 bug above, a real bug that had shipped past AI's own test suite. Decided to fix both shared requirement gaps immediately rather than deferring them, and ran and verified the seed script, the full pytest suite, and the demo script's commands at every step.