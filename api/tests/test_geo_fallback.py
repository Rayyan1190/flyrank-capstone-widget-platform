from sqlalchemy import select

from app.database import AsyncSessionLocal
from app.models.submission import Submission
from app.services import geo_service
from tests.test_submissions import create_widget_and_get_id


async def get_latest_submission_for_widget(widget_id: str) -> Submission:
    # A fresh session on purpose, this reads back what the request
    # handler actually committed, not anything held in memory locally.
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Submission).where(Submission.widget_id == widget_id)
        )
        return result.scalars().first()


async def test_provider_a_down_falls_back_to_provider_b(client, monkeypatch):
    async def provider_a_fails(ip_address: str) -> geo_service.GeoResult:
        raise ConnectionError("provider A is down")

    async def provider_b_succeeds(ip_address: str) -> geo_service.GeoResult:
        return geo_service.GeoResult(country="Canada", city="Toronto")

    monkeypatch.setattr(geo_service, "fetch_from_provider_a", provider_a_fails)
    monkeypatch.setattr(geo_service, "fetch_from_provider_b", provider_b_succeeds)

    widget_id = await create_widget_and_get_id(
        client, "cta_popover", {"fields": ["email"]}
    )
    response = await client.post(
        "/submissions",
        json={"widget_id": widget_id, "form_data": {"email": "ada@example.com"}},
    )
    assert response.status_code == 200

    submission = await get_latest_submission_for_widget(widget_id)
    assert submission is not None
    assert submission.geo_country == "Canada"
    assert submission.geo_city == "Toronto"


async def test_both_providers_down_submission_still_stored_without_geo(client, monkeypatch):
    async def provider_fails(ip_address: str) -> geo_service.GeoResult:
        raise ConnectionError("provider is down")

    monkeypatch.setattr(geo_service, "fetch_from_provider_a", provider_fails)
    monkeypatch.setattr(geo_service, "fetch_from_provider_b", provider_fails)

    widget_id = await create_widget_and_get_id(
        client, "cta_popover", {"fields": ["email"]}
    )
    response = await client.post(
        "/submissions",
        json={"widget_id": widget_id, "form_data": {"email": "ada@example.com"}},
    )
    # Degrading to no geo data must never turn into a failed submission.
    assert response.status_code == 200

    submission = await get_latest_submission_for_widget(widget_id)
    assert submission is not None
    assert submission.geo_country is None
    assert submission.geo_city is None