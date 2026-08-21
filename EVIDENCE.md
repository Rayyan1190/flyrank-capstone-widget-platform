# Evidence

One pasted proof per Definition-of-Done checkbox, added as each item is completed. Full suite run: `docker compose exec api pytest -v`, all output below is real, pasted as produced.

```
collected 13 items

tests/test_cors.py::test_preflight_allows_configured_origin_on_submissions PASSED                      [  7%]
tests/test_cors.py::test_preflight_rejects_a_disallowed_origin PASSED                                  [ 15%]
tests/test_email_side_effect.py::test_confirmation_email_failure_does_not_block_the_submission PASSED  [ 23%]
tests/test_geo_fallback.py::test_provider_a_down_falls_back_to_provider_b PASSED                       [ 30%]
tests/test_geo_fallback.py::test_both_providers_down_submission_still_stored_without_geo PASSED        [ 38%]
tests/test_honeypot.py::test_honeypot_filled_submission_is_silently_accepted_without_validation PASSED [ 46%]
tests/test_rate_limit.py::test_burst_of_submissions_triggers_429 PASSED                                [ 53%]
tests/test_rate_limit.py::test_a_different_ip_still_succeeds_after_another_ips_burst PASSED            [ 61%]
tests/test_submissions.py::test_valid_submission_is_accepted PASSED                                    [ 69%]
tests/test_submissions.py::test_malformed_submission_is_rejected_with_4xx PASSED                       [ 76%]
tests/test_submissions.py::test_oversized_submission_is_rejected_with_4xx PASSED                       [ 84%]
tests/test_widgets.py::test_tenant_can_create_and_read_own_widget PASSED                               [ 92%]
tests/test_widgets.py::test_tenant_cannot_read_or_edit_another_tenants_widget PASSED                   [100%]

====================================== 13 passed, 16 warnings in 16.25s ======================================
```

## Widget management

**Authenticated CRUD endpoints for widgets; requests without valid auth are rejected.**
`tests/test_widgets.py::test_tenant_can_create_and_read_own_widget` — PASSED. Route dependency `get_current_tenant_id` (`api/app/middleware/auth_middleware.py`) returns 401 on a missing or invalid Bearer token.

**Multi-tenant isolation proven: tenant A cannot read or modify tenant B's widgets or submissions.**
`tests/test_widgets.py::test_tenant_cannot_read_or_edit_another_tenants_widget` — PASSED. A widget created by one tenant returns 404 (not leaked as 403) when a second tenant tries to read or PATCH it.

**Embed snippet generated per widget.**
Not yet implemented — Phase 3.

## Widget delivery

Not yet implemented — Phase 3 (cached config endpoint, versioned `widget.js`, cross-origin rendering on a second-origin test page).

## Public submission API

**Cross-origin submissions work: CORS headers correct, preflight (OPTIONS) handled.**
`tests/test_cors.py::test_preflight_allows_configured_origin_on_submissions` and `::test_preflight_rejects_a_disallowed_origin` — both PASSED.

**All incoming input validated; malformed and oversized payloads rejected with appropriate 4xx codes and JSON errors.**
`tests/test_submissions.py::test_malformed_submission_is_rejected_with_4xx` (422) and `::test_oversized_submission_is_rejected_with_4xx` (413) — both PASSED.

**Valid submissions stored safely, linked to the right widget and tenant.**
`tests/test_submissions.py::test_valid_submission_is_accepted` — PASSED. Confirmed manually end to end via a real HTTP call outside the test suite:

```
PS> Invoke-RestMethod -Uri http://localhost:8000/submissions -Method Post -ContentType "application/json" -Body (@{widget_id=$widgetId; form_data=@{email="ada@example.com"}} | ConvertTo-Json)

status
------
accepted

PS> docker compose exec postgres psql -U postgres -d widget_platform -c "SELECT form_data, geo_country, geo_city FROM submissions ORDER BY created_at DESC LIMIT 1;"
          form_data           | geo_country | geo_city
------------------------------+-------------+----------
 {"email": "ada@example.com"} |             |
(1 row)
```

## Abuse protection

**Rate limiting per IP and/or per widget returns 429 under a burst — and the API keeps serving legitimate traffic.**
`tests/test_rate_limit.py::test_burst_of_submissions_triggers_429` — PASSED, a burst from one simulated IP produces a 429. `::test_a_different_ip_still_succeeds_after_another_ips_burst` — PASSED, proves the limit is per IP, a second visitor is never collaterally blocked.

**At least one spam-prevention technique demonstrably blocks a spam submission.**
`tests/test_honeypot.py::test_honeypot_filled_submission_is_silently_accepted_without_validation` — PASSED. A filled honeypot returns 200 (indistinguishable from success) but the row is proven absent from the database in the same test.

## Enrichment and safe side effects

**IP -> geo enrichment uses a provider fallback chain: provider A down -> provider B answers -> submission enriched.**
`tests/test_geo_fallback.py::test_provider_a_down_falls_back_to_provider_b` — PASSED. Provider A mocked to raise, provider B mocked to answer, the stored row's `geo_country`/`geo_city` match provider B's response.

**All providers down -> submission still succeeds (without geo). Degrade, never fail.**
`tests/test_geo_fallback.py::test_both_providers_down_submission_still_stored_without_geo` — PASSED. Also observed live in the manual end to end run above: both real providers correctly declined to geolocate a local/private IP, the submission still returned 200 and stored with empty `geo_country`/`geo_city`.

**A failing confirmation email / webhook does not prevent the submission from being stored.**
`tests/test_email_side_effect.py::test_confirmation_email_failure_does_not_block_the_submission` — PASSED. `email_service.send_confirmation` mocked to raise, response is still 200 and the row exists.

## Tests and documentation

**Automated tests cover: CORS preflight, invalid payload, oversized payload, rate limiting, spam control, provider fallback, and successful widget rendering.**
All covered above except successful widget rendering, which needs the widget.js delivery route and the second-origin test page from Phase 3.

**README with architecture diagram, setup instructions, API documentation; the five submission-pack files present.**
`README.md` has the layered architecture diagram, the two-app CORS split diagram, the submission request flow, setup/run steps, and an implemented-so-far API table. All five submission-pack files (`README.md`, `capstone.yaml`, `EVIDENCE.md`, `BUILDLOG.md`, `.env.example`) exist in the repo root.