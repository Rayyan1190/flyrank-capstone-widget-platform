# Embeddable Widget & Lead Capture Platform

A backend platform that lets a customer create an embeddable widget (signup form or CTA popover), hand out a single `<script>` tag, and safely accept submissions from any website on the public internet, validated, rate limited, spam filtered, geo enriched, and shown in an owner dashboard.

Built as the FlyRank Internship Backend Track capstone.

## Architecture

Full design detail (data model, indexes, non-goal) lives in [DESIGN.md](DESIGN.md). Summary below.

```
Router  ->  Service  ->  Repository  ->  Database
(HTTP)      (logic)      (queries)       (Postgres)
```

A router never queries the database directly, a repository never contains business logic. Two ASGI apps split the surface by trust level:

```
main app (no CORS)                    public_app (CORS enabled, mounted at "/")
  /health                                GET  /widget.v1.js         (long cache, versioned)
  POST /auth/signup, /auth/login         GET  /widgets/:id/config   (short cache)
  /widgets            (owner, JWT)       POST /submissions          (rate limited, per IP)
  /dashboard           (owner, JWT)
```

Owner routes carry no CORS headers at all, so a browser refuses to let any cross origin page read their responses even with a stolen token. Only the public sub app is reachable cross origin.

### Embed flow

```
Customer pastes <script src="http://localhost:8000/widget.v1.js?id=abc123">
  -> browser loads widget.v1.js (long cache, versioned url)
  -> widget.v1.js fetches GET /widgets/:id/config (short cache, CORS enabled)
  -> widget.v1.js renders the form in the host page, adds a hidden honeypot field
  -> visitor submits -> POST /submissions (cross origin, CORS, rate limited)
```

### Submission request flow

```
POST /submissions
  -> rate limit check (Redis, per IP)               -> 429 if flooded
  -> raw body size check                            -> 413 if oversized
  -> Pydantic structural validation                 -> 422 if malformed
  -> honeypot check (before real field validation)  -> silently accepted, never stored, if filled
  -> idempotency check (widget_id + idempotency_key) -> a repeated key returns the original row, nothing re-runs
  -> per widget type field validation                -> 422 if the real fields don't match
  -> geo enrichment: provider A, on failure provider B, on failure None
  -> submission saved, tenant isolated, unique constraint backstops the idempotency check under a race
  -> confirmation email scheduled as a background task (off the request path), retried up to 3 times, failure only logged
  -> 200
```

## Setup

Requires Docker Desktop. No credit card, no external accounts needed for local development.

```bash
git clone <this-repo-url>
cd flyrank-capstone-widget-platform
docker compose up -d --build
docker compose exec api alembic upgrade head
docker compose exec api python -m app.seed
```

This starts five containers: `api` (port 8000), `postgres`, `redis`, `mailpit` (inbox UI on port 8025), and `customer-site` (port 5500), a plain HTML page standing in for a real customer's website, on a genuinely different origin than the api. The seed step creates a demo tenant (`demo@flyrank.dev` / `demo-password-123`), two widgets, and five sample submissions, and prints both widgets' embed snippets. Safe to re-run, it skips itself if the demo tenant already exists.

Verify it's up:

```bash
curl http://localhost:8000/health
```

Run the automated tests:

```bash
docker compose exec api pytest -v
```

### Trying the full embed flow by hand

```powershell
$signup = Invoke-RestMethod -Uri http://localhost:8000/auth/signup -Method Post -ContentType "application/json" -Body '{"email":"demo-owner@example.com","password":"correct-horse-1"}'
$token = $signup.access_token

$widget = Invoke-RestMethod -Uri http://localhost:8000/widgets -Method Post -Headers @{Authorization = "Bearer $token"} -ContentType "application/json" -Body '{"type":"signup","title":"Join our newsletter","form_fields":{"fields":["name","email"]},"button_text":"Sign up"}'
$widget.embed_snippet
```

The response includes a ready made `embed_snippet` field, the exact line to paste, no manual id assembly needed. Paste it into `customer-site-test/index.html` in place of the existing `<script>` tag, then open [http://localhost:5500](http://localhost:5500). The widget renders live on a page it was never built for. Submitting it lands a row in Postgres and a confirmation email in Mailpit's inbox at [http://localhost:8025](http://localhost:8025).

A full rehearsed demo script (including a live failure) lives in [DEMO_SCRIPT.md](DEMO_SCRIPT.md).

## API

Owner API, requires `Authorization: Bearer <token>`:

| Method | Path | Notes |
|---|---|---|
| POST | `/auth/signup` | Returns a JWT |
| POST | `/auth/login` | Returns a JWT |
| POST | `/widgets` | Create a widget, scoped to the caller's tenant, response includes a ready made `embed_snippet` |
| GET | `/widgets` | List the caller's widgets |
| GET | `/widgets/:id` | 404 if it belongs to another tenant |
| PATCH | `/widgets/:id` | Bumps the widget's version |
| DELETE | `/widgets/:id` | |
| GET | `/dashboard/submissions` | Paginated, `limit`/`offset` query params |
| GET | `/dashboard/stats` | Valid vs spam counts, per widget, per country |

Public API, no auth, CORS enabled:

| Method | Path | Notes |
|---|---|---|
| GET | `/widget.v1.js` | The embeddable script, cached for a year, immutable |
| GET | `/widgets/:id/config` | Public safe fields only, cached 60 seconds |
| POST | `/submissions` | `widget_id`, `form_data`, optional `honeypot`, optional `idempotency_key`, rate limited per IP |

## Shared program requirements

The internship's cross program checklist, and where each one lives here:

| # | Requirement | Where |
|---|---|---|
| 1 | Layered architecture | `routers -> services -> repositories -> models`, see Architecture above |
| 2 | Validation at the boundary | Pydantic schemas per widget type, raw body size cap, 4xx never 500 |
| 3 | Background job, off the request path, retries + failure alert | Confirmation email via `BackgroundTasks`, 3 attempts with backoff, a loud log line on final failure |
| 4 | Real persistence, migrations, indexes, isolated tenants | Alembic migrations, indexes documented in `DESIGN.md`, `tenant_id` filtered in every query |
| 5 | Idempotency where it matters | `idempotency_key` on `/submissions`, unique constraint as a race safe backstop |
| 6 | Secrets clean | Everything through `.env`, passwords bcrypt hashed, nothing secret ever logged |
| 7 | Cost tracked, if AI used | Not applicable, this app makes no AI/LLM calls at runtime |
| 8 | Tests that matter | 21 automated tests, the scary cases covered deterministically |

## Limitations

Honest, as of the end of Phase 4's build (demo not yet rehearsed):

- Widget types are fixed at two (`signup`, `cta_popover`) with fixed field sets by design, not a form builder, per the manual's own guidance to prove the pattern rather than build a form builder startup.
- Geo enrichment will show no geo data when called from a local or Docker internal IP, since neither free provider can geolocate a private address, this is correct fallback behavior, not a bug.
- Rate limiting and CORS apply only to the public sub app (`/widget.v1.js`, `/widgets/:id/config`, `/submissions`), the owner API has neither, since it is never meant to be called from an arbitrary browser origin.
- The widget UI is intentionally minimal (unstyled inputs and a button), the manual is explicit that the grade lives in the backend, not the CSS.
- The end to end widget test (`test_widget_renders_and_submits_successfully`) chains the same API calls widget.v1.js makes rather than driving a real browser, no headless browser tooling is part of this build, kept out deliberately to avoid a large, mostly unrelated dependency for a backend focused capstone.
- No stretch goals attempted (§9 of the manual): production bundle minification, real time dashboard, targeting rules, GDPR flow, and bot defense are all out of scope for this build.