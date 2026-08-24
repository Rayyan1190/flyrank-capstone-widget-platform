# Evidence

One pasted proof per Definition-of-Done checkbox. Full suite run: `docker compose exec api pytest -v`, all output below is real, pasted as produced.

```
collected 19 items

tests/test_config_delivery.py::test_widget_config_is_public_safe_and_small_with_short_cache PASSED                       [  5%]
tests/test_cors.py::test_preflight_allows_configured_origin_on_submissions PASSED                                        [ 10%]
tests/test_cors.py::test_preflight_rejects_a_disallowed_origin PASSED                                                    [ 15%]
tests/test_dashboard.py::test_dashboard_submissions_are_scoped_to_the_caller_tenant PASSED                               [ 21%]
tests/test_dashboard.py::test_dashboard_stats_are_scoped_to_the_caller_tenant PASSED                                     [ 26%]
tests/test_delivery.py::test_widget_script_is_served_with_a_long_immutable_cache_header PASSED                           [ 31%]
tests/test_email_side_effect.py::test_confirmation_email_failure_does_not_block_the_submission PASSED                    [ 36%]
tests/test_embed_snippet.py::test_widget_response_includes_a_ready_made_embed_snippet PASSED                             [ 42%]
tests/test_geo_fallback.py::test_provider_a_down_falls_back_to_provider_b PASSED                                         [ 47%]
tests/test_geo_fallback.py::test_both_providers_down_submission_still_stored_without_geo PASSED                          [ 52%]
tests/test_honeypot.py::test_honeypot_filled_submission_is_silently_accepted_without_validation PASSED                   [ 57%]
tests/test_rate_limit.py::test_burst_of_submissions_triggers_429 PASSED                                                  [ 63%]
tests/test_rate_limit.py::test_a_different_ip_still_succeeds_after_another_ips_burst PASSED                              [ 68%]
tests/test_submissions.py::test_valid_submission_is_accepted PASSED                                                      [ 73%]
tests/test_submissions.py::test_malformed_submission_is_rejected_with_4xx PASSED                                         [ 78%]
tests/test_submissions.py::test_oversized_submission_is_rejected_with_4xx PASSED                                         [ 84%]
tests/test_widget_end_to_end.py::test_widget_renders_and_submits_successfully PASSED                                     [ 89%]
tests/test_widgets.py::test_tenant_can_create_and_read_own_widget PASSED                                                 [ 94%]
tests/test_widgets.py::test_tenant_cannot_read_or_edit_another_tenants_widget PASSED                                     [100%]

=============================================== 19 passed, 26 warnings in 16.59s ===============================================
```

## Widget management

**Authenticated CRUD endpoints for widgets; requests without valid auth are rejected.**
`tests/test_widgets.py::test_tenant_can_create_and_read_own_widget`: PASSED. `get_current_tenant_id` (`api/app/middleware/auth_middleware.py`) returns 401 on a missing or invalid Bearer token.

**Multi-tenant isolation proven: tenant A cannot read or modify tenant B's widgets or submissions.**
`tests/test_widgets.py::test_tenant_cannot_read_or_edit_another_tenants_widget` and `tests/test_dashboard.py::test_dashboard_submissions_are_scoped_to_the_caller_tenant` / `::test_dashboard_stats_are_scoped_to_the_caller_tenant`, all PASSED.

**Embed snippet generated per widget.**
`tests/test_embed_snippet.py::test_widget_response_includes_a_ready_made_embed_snippet`: PASSED. `WidgetResponse.embed_snippet` (`api/app/schemas/widget.py`) is a computed field built from `public_api_base_url` and the widget's own id.

## Widget delivery

**Public config endpoint serves a small payload with correct HTTP cache headers.**
`tests/test_config_delivery.py::test_widget_config_is_public_safe_and_small_with_short_cache`: PASSED. Asserts `max-age=60`, absence of `tenant_id`/`created_at`, and a payload under 2000 bytes.

**Widget JavaScript is served as a versioned bundle.**
`tests/test_delivery.py::test_widget_script_is_served_with_a_long_immutable_cache_header`: PASSED. `GET /widget.v1.js` returns `Cache-Control: public, max-age=31536000, immutable`.

**The widget renders on a page served from a different origin than your API.**
Verified manually in a real browser: `customer-site-test/index.html`, served from `http://localhost:5500` (a separate `customer-site` container), rendered the signup form live via `widget.v1.js` fetched from `http://localhost:8000`. Submitting it produced a real confirmation email in Mailpit addressed to the entered email, "Thanks for reaching out to Join our newsletter," proving the full round trip (render, fetch config, submit, store, side effect) worked cross origin. Also covered automatically by `tests/test_widget_end_to_end.py::test_widget_renders_and_submits_successfully`: PASSED, which chains the same calls widget.v1.js makes (fetch script, fetch config, submit, confirm via dashboard).

## Public submission API

**Cross-origin submissions work: CORS headers correct, preflight (OPTIONS) handled.**
`tests/test_cors.py::test_preflight_allows_configured_origin_on_submissions` and `::test_preflight_rejects_a_disallowed_origin`, both PASSED.

**All incoming input validated; malformed and oversized payloads rejected with appropriate 4xx codes and JSON errors.**
`tests/test_submissions.py::test_malformed_submission_is_rejected_with_4xx` (422) and `::test_oversized_submission_is_rejected_with_4xx` (413), both PASSED.

**Valid submissions stored safely, linked to the right widget and tenant.**
`tests/test_submissions.py::test_valid_submission_is_accepted`: PASSED. Confirmed manually end to end:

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

**Rate limiting per IP and/or per widget returns 429 under a burst, and the API keeps serving legitimate traffic.**
`tests/test_rate_limit.py::test_burst_of_submissions_triggers_429`: PASSED, a burst from one simulated IP produces a 429. `::test_a_different_ip_still_succeeds_after_another_ips_burst`: PASSED, proves the limit is per IP, a second visitor is never collaterally blocked.

**At least one spam-prevention technique demonstrably blocks a spam submission.**
`tests/test_honeypot.py::test_honeypot_filled_submission_is_silently_accepted_without_validation`: PASSED. A filled honeypot returns 200 (indistinguishable from success) but the row is proven absent from the database in the same test.

## Enrichment and safe side effects

**IP -> geo enrichment uses a provider fallback chain: provider A down -> provider B answers -> submission enriched.**
`tests/test_geo_fallback.py::test_provider_a_down_falls_back_to_provider_b`: PASSED. Provider A mocked to raise, provider B mocked to answer, the stored row's `geo_country`/`geo_city` match provider B's response.

**All providers down -> submission still succeeds (without geo). Degrade, never fail.**
`tests/test_geo_fallback.py::test_both_providers_down_submission_still_stored_without_geo`: PASSED. Also observed live in the manual end to end run above: both real providers correctly declined to geolocate a local/private IP, the submission still returned 200 and stored with empty `geo_country`/`geo_city`.

**A failing confirmation email / webhook does not prevent the submission from being stored.**
`tests/test_email_side_effect.py::test_confirmation_email_failure_does_not_block_the_submission`: PASSED. `email_service.send_confirmation` mocked to raise, response is still 200, the row exists, and the mock's call count confirms it was retried the full `EMAIL_MAX_ATTEMPTS` (3) times before giving up.

## Shared program requirements (beyond this capstone's own §6 list)

Found during a full re-read of the manual, page 10's cross program checklist, and fixed:

**#3: background job, off the request path, retries + failure alert.**
The confirmation email now runs via FastAPI `BackgroundTasks` (`api/app/services/submission_service.py`), scheduled after the response is already committed, retried up to 3 times with backoff, and a `logger.error` failure alert on final exhaustion. `tests/test_email_side_effect.py` asserts the retry count.

**#5: idempotency where it matters.**
`/submissions` accepts an optional `idempotency_key`. A repeated key for the same widget returns the original row instead of creating a duplicate, backed by a partial unique index (`widget_id`, `idempotency_key`) as a race safe backstop, not just an application level check.

```
tests/test_idempotency.py::test_retried_submission_with_same_key_creates_only_one_row PASSED
tests/test_idempotency.py::test_submissions_without_a_key_are_never_deduplicated PASSED
```

Full suite after both fixes: 21 passed (19 from the run above, plus the 2 new idempotency tests; `test_email_side_effect.py` gained a stronger assertion inside its existing test rather than a new test function).

## Tests and documentation

**Automated tests cover: CORS preflight, invalid payload, oversized payload, rate limiting, spam control, provider fallback, and successful widget rendering.**
All seven covered above, all PASSED in the run at the top of this file.

**README with architecture diagram, setup instructions, API documentation; the five submission-pack files present.**
`README.md` has the layered architecture diagram, the two-app CORS split diagram, the embed flow diagram, the submission request flow, setup/run steps (including the customer site container), a manual walkthrough, a full API table, and an honest limitations section. All five submission-pack files (`README.md`, `capstone.yaml`, `EVIDENCE.md`, `BUILDLOG.md`, `.env.example`) exist in the repo root.