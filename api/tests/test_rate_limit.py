from httpx import AsyncClient, ASGITransport

from app.config import settings
from app.main import app
from tests.test_submissions import create_widget_and_get_id


def make_client(fake_ip: str) -> AsyncClient:
    # slowapi keys the limiter on request.client.host, ASGITransport
    # lets a test control that value directly, which is what makes it
    # possible to simulate two genuinely different visitors in process.
    transport = ASGITransport(app=app, client=(fake_ip, 12345))
    return AsyncClient(transport=transport, base_url="http://test")


async def test_burst_of_submissions_triggers_429():
    async with make_client("10.0.0.1") as attacker:
        widget_id = await create_widget_and_get_id(
            attacker, "cta_popover", {"fields": ["email"]}
        )

        statuses = []
        # A few requests past the configured limit, so the burst is
        # guaranteed to cross the threshold rather than land right on it.
        for _ in range(settings.rate_limit_per_minute + 5):
            response = await attacker.post(
                "/submissions",
                json={"widget_id": widget_id, "form_data": {"email": "flood@example.com"}},
            )
            statuses.append(response.status_code)

        assert 429 in statuses


async def test_a_different_ip_still_succeeds_after_another_ips_burst():
    async with make_client("10.0.0.2") as attacker, make_client("10.0.0.3") as legit_user:
        widget_id = await create_widget_and_get_id(
            legit_user, "cta_popover", {"fields": ["email"]}
        )

        # Flood entirely from the attacker's simulated IP until it is
        # rate limited, the legitimate user's IP never sends any of these.
        for _ in range(settings.rate_limit_per_minute + 5):
            await attacker.post(
                "/submissions",
                json={"widget_id": widget_id, "form_data": {"email": "flood@example.com"}},
            )

        # Proves the limiter's key is per IP, not global, one flooded
        # visitor must never take down the endpoint for everyone else.
        response = await legit_user.post(
            "/submissions",
            json={"widget_id": widget_id, "form_data": {"email": "legit@example.com"}},
        )
        assert response.status_code == 200