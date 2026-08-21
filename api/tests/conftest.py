import pytest
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.services import geo_service


@pytest.fixture
async def client():
    # ASGITransport calls the app directly in process, no real network
    # socket, so tests run fast and never depend on the server already
    # being up separately.
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture(autouse=True)
def mock_geo_providers(monkeypatch):
    # Applied to every test automatically, real network calls to a
    # geo provider have no place in an automated suite. A test that
    # specifically exercises the fallback chain overrides this again locally.
    async def always_succeeds(ip_address: str) -> geo_service.GeoResult:
        return geo_service.GeoResult(country="Testland", city="Test City")

    monkeypatch.setattr(geo_service, "fetch_from_provider_a", always_succeeds)
    monkeypatch.setattr(geo_service, "fetch_from_provider_b", always_succeeds)