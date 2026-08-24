# Design Doc: Embeddable Widget & Lead Capture Platform

## Problem

Let a customer create a widget (signup form or CTA popover), give them a single `<script>` tag, and safely accept form submissions from any website on the public internet, including validation, abuse protection, geo enrichment, and a dashboard.

## Non-goal

No real CDN, domain, or hosting. The "customer site" is a plain HTML file served on a second local port. No form builder with arbitrary custom fields, only the two fixed widget types described below.

## Stack

Python + FastAPI, PostgreSQL via Docker, SQLAlchemy + Alembic migrations, JWT auth, Redis backed rate limiting via slowapi, Mailpit as the local SMTP catcher, pytest + httpx AsyncClient for tests.

## Data model

### tenants
| field | type | notes |
|---|---|---|
| id | UUID, PK | this same value is the tenant_id every other table references |
| email | string, unique | login identifier |
| password_hash | string | bcrypt hash, never the raw password |
| created_at | timestamp | |

One tenant maps to exactly one login for this capstone's scope, so tenant and user identity are the same row. No separate users table.

### widgets
| field | type | notes |
|---|---|---|
| id | UUID, PK | |
| tenant_id | UUID, FK -> tenants.id | indexed |
| type | enum: signup, cta_popover | |
| title | string | |
| description | string, nullable | |
| form_fields | JSON | signup: name + email. cta_popover: email + button config |
| button_text | string | |
| display_options | JSON | |
| version | int | bumped on edit, drives cache busting on the script URL |
| created_at | timestamp | |

### submissions
| field | type | notes |
|---|---|---|
| id | UUID, PK | |
| widget_id | UUID, FK -> widgets.id | |
| tenant_id | UUID, FK -> tenants.id | indexed |
| form_data | JSON | validated against the owning widget's form_fields |
| ip_address | string | |
| geo_country | string, nullable | |
| geo_city | string, nullable | |
| status | enum: valid, spam | |
| idempotency_key | string, nullable | client generated, partial unique index scoped to widget_id |
| created_at | timestamp | composite index with widget_id |

## Indexes

- `widgets.tenant_id`: every owner query and every submission write filters by this column, it is the tenant isolation boundary.
- `submissions (widget_id, created_at)` composite: backs the dashboard's per widget over time queries, which always filter on this exact pair.
- `submissions (widget_id, idempotency_key)` unique, partial (only when the key is not null): this is what makes a retried request with the same key resolve to one row instead of two.

## Layered architecture

```
Router  ->  Service  ->  Repository  ->  Database
(HTTP)      (logic)      (queries)       (Postgres)
```

A router never queries the database directly. A repository never contains business logic. This boundary is what lets the database or a geo provider be swapped without touching business logic.

## API contracts

### Owner API: auth + widgets CRUD (authenticated, JWT Bearer)
- `POST /auth/signup`
- `POST /auth/login`
- `POST /widgets`
- `GET /widgets`
- `GET /widgets/:id`
- `PATCH /widgets/:id`
- `DELETE /widgets/:id`

### Dashboard (authenticated, JWT Bearer)
- `GET /dashboard/submissions`
- `GET /dashboard/stats`

### Public delivery (no auth, cached, CORS enabled)
- `GET /widget.v{n}.js`
- `GET /widgets/:id/config`

### Public submission (no auth, CORS enabled, rate limited)
- `POST /submissions`

## Embed flow

```
Customer pastes <script src="widget.v1.js?id=abc123">
  -> browser loads widget.v1.js (long cache, versioned URL)
  -> widget.js fetches GET /widgets/:id/config (short cache)
  -> widget.js renders the form in the host page
  -> visitor submits -> POST /submissions (cross origin, CORS, rate limited)
```

## Submission request flow

```
POST /submissions
  -> rate limit check (Redis, per IP)         -> 429 if flooded
  -> raw body size check                      -> 413 if oversized
  -> CORS / preflight handled
  -> honeypot check (raw, before schema validation) -> silently dropped if filled
  -> idempotency check (widget_id + idempotency_key) -> same key seen before? return that row, nothing else runs again
  -> Pydantic schema validation against widget.form_fields -> 4xx if invalid
  -> geo_service.enrich(ip): provider A, on failure provider B, on failure None
  -> submission_repository.save(...)          -> unique constraint on (widget_id, idempotency_key) as the race safe backstop
  -> background_tasks.add_task(send confirmation, retried up to 3 times) -> scheduled after the response, never awaited by the visitor
  -> 200
```

## Docker services

`api`, `postgres`, `redis`, `mailpit`.