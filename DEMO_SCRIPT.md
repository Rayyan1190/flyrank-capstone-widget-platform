# Demo script: literal spoken lines

Target: ~6 minutes. Maps 1:1 to §13 of the capstone manual. Run `docker compose up -d --build`, `docker compose exec api alembic upgrade head`, and `docker compose exec api python -m app.seed` before starting, so the dashboard already has enriched demo data to show alongside the live actions below.

Pre-demo: log in as the demo tenant and keep the token handy.

```powershell
$login = Invoke-RestMethod -Uri http://localhost:8000/auth/login -Method Post -ContentType "application/json" -Body '{"email":"demo@flyrank.dev","password":"demo-password-123"}'
$token = $login.access_token
```

---

**1. Create a widget, show the snippet.**

> "Let's create a widget the way any customer would, one API call, authenticated."

```powershell
$widget = Invoke-RestMethod -Uri http://localhost:8000/widgets -Method Post -Headers @{Authorization = "Bearer $token"} -ContentType "application/json" -Body '{"type":"signup","title":"Live demo signup","form_fields":{"fields":["name","email"]},"button_text":"Sign up"}'
$widget.embed_snippet
```

> "That's the entire integration. One line. No config file, no dashboard click through. The API hands back the exact script tag to paste."

**2. Open the customer site, watch it render.**

Paste the printed `embed_snippet` into `customer-site-test/index.html` in place of the existing `<script>` tag, then open [http://localhost:5500](http://localhost:5500).

> "This page has zero relationship to our own codebase, it's served from a completely different container, a different origin. And there's the widget, rendering live."

**3. Submit it, show the dashboard.**

Fill in the form on the page and submit.

> "That request just crossed origins, passed CORS preflight, got validated, and landed in Postgres."

```powershell
Invoke-RestMethod -Uri http://localhost:8000/dashboard/stats -Headers @{Authorization = "Bearer $token"}
```

> "And here's the seeded data alongside it, leads from New York, London, Toronto, this is what IP to geo enrichment looks like once it succeeds. Locally, the row we just submitted won't carry geo data, because our own request came from a private Docker network address, which no public geo provider can resolve. That's the fallback chain correctly degrading, not a bug."

**4. Attack it.**

> "Now let's attack our own API."

```powershell
# Invalid payload, Windows PowerShell 5.1 throws on a non 2xx status,
# so a non 500 failure is caught and its real status code printed.
try {
  Invoke-RestMethod -Uri http://localhost:8000/submissions -Method Post -ContentType "application/json" -Body (@{widget_id=$widget.id; form_data=@{email="not-an-email"}} | ConvertTo-Json)
} catch {
  $_.Exception.Response.StatusCode
}
```

> "Clean 422, not a 500."

```powershell
# A burst, same catch pattern, this prints the status of every
# request so the 429s are visible instead of halting the loop.
1..15 | ForEach-Object {
  try {
    Invoke-RestMethod -Uri http://localhost:8000/submissions -Method Post -ContentType "application/json" -Body (@{widget_id=$widget.id; form_data=@{name="Flood";email="flood@example.com"}} | ConvertTo-Json)
    Write-Output "200"
  } catch {
    $_.Exception.Response.StatusCode
  }
}
```

> "Somewhere in there, a 429 shows up, and the very next legitimate request still succeeds, because the limit is per visitor, not global."

**5. Break the email side effect, live.**

> "Now the one I'm going to break on purpose."

```bash
docker compose stop mailpit
```

Submit the form again from the customer site page.

> "Mailpit, our confirmation email service, is down right now. Watch what happens."

Show the response is still a success, and the row still lands in the dashboard.

> "Non critical failures never break the main path. The lead is captured either way."

```bash
docker compose start mailpit
```

**6. Close on the dashboard.**

```powershell
Invoke-RestMethod -Uri http://localhost:8000/dashboard/stats -Headers @{Authorization = "Bearer $token"}
```

> "Submissions, per widget breakdown, geo breakdown, and a spam count from a honeypot catch we never even had to think about during this demo. This application safely accepts data from websites it doesn't own."

---

## Rehearsal log

Fill in as you rehearse.

- **Rehearsal 1** (untimed): note anything that broke or felt slow here.
- **Fixes applied:**
- **Rehearsal 2** (timed): actual time taken:
