# Embeddable Widget & Lead Capture Platform

A backend platform that lets a customer create an embeddable widget (signup form or CTA popover), hand out a single `<script>` tag, and safely accept submissions from any website on the public internet — validated, rate limited, spam filtered, geo enriched, and shown in an owner dashboard.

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
  /health                                /submissions   (rate limited, per IP)
  /auth/signup, /auth/login
  /widgets            (owner, JWT)
```

Owner routes carry no CORS headers at all, so a browser refuses to let any cross origin page read their responses even with a stolen token. Only the public sub app is reachable cross origin.

### Submission request flow

```
POST /submissions
  -> rate limit check (Redis, per IP)               -> 429 if flooded
  -> raw body size check                            -> 413 if oversized
  -> Pydantic structural validation                 -> 422 if malformed
  -> honeypot check (before real field validation)  -> silently accepted, never stored, if filled
  -> per widget type field validation                -> 422 if the real fields don't match
  -> geo enrichment: provider A, on failure provider B, on failure None
  -> submission saved, tenant isolated
  -> confirmation email (Mailpit), failure only logged, never blocks the response
  -> 200
```

## Setup

Requires Docker Desktop. No credit card, no external accounts needed for local development.

```bash
git clone <this-repo-url>
cd flyrank-capstone-widget-platform
docker compose up -d --build
docker compose exec api alembic upgrade head
```

Verify it's up:

```bash
curl http://localhost:8000/health
```

Run the automated tests:

```bash
docker compose exec api pytest -v
```

Mailpit's inbox (confirmation emails land here): [http://localhost:8025](http://localhost:8025)

## API (implemented so far)

Owner API, requires `Authorization: Bearer <token>`:

| Method | Path | Notes |
|---|---|---|
| POST | `/auth/signup` | Returns a JWT |
| POST | `/auth/login` | Returns a JWT |
| POST | `/widgets` | Create a widget, scoped to the caller's tenant |
| GET | `/widgets` | List the caller's widgets |
| GET | `/widgets/:id` | 404 if it belongs to another tenant |
| PATCH | `/widgets/:id` | Bumps the widget's version |
| DELETE | `/widgets/:id` | |

Public API, no auth, CORS enabled, rate limited:

| Method | Path | Notes |
|---|---|---|
| POST | `/submissions` | `widget_id`, `form_data`, optional `honeypot` |

## Limitations

Honest, as of the end of Phase 2:

- The dashboard API, the widget script (`widget.js`), and the public widget config endpoint do not exist yet, they are Phase 3.
- There is no customer facing test page yet, so cross origin rendering has not been demonstrated end to end, only cross origin CORS behavior has.
- No seed script yet, every test creates its own tenant and widget on the fly, this is Phase 4.
- Geo enrichment will show no geo data when called from a local or Docker internal IP, since neither free provider can geolocate a private address, this is correct fallback behavior, not a bug.
- Rate limiting and CORS apply only to `/submissions`, the owner API has neither, since it is never meant to be called from an arbitrary browser origin.