from dataclasses import dataclass

import httpx

from app.config import settings


@dataclass
class GeoResult:
    country: str | None
    city: str | None


async def fetch_from_provider_a(ip_address: str) -> GeoResult:
    async with httpx.AsyncClient(timeout=3.0) as http_client:
        response = await http_client.get(f"{settings.geo_provider_a_url}/{ip_address}")
    response.raise_for_status()
    data = response.json()
    # ip-api.com answers 200 even for a failed lookup, the real
    # success signal is this status field, not the http status code.
    if data.get("status") != "success":
        raise ValueError(data.get("message", "ip-api lookup failed"))
    return GeoResult(country=data.get("country"), city=data.get("city"))


async def fetch_from_provider_b(ip_address: str) -> GeoResult:
    async with httpx.AsyncClient(timeout=3.0) as http_client:
        response = await http_client.get(f"{settings.geo_provider_b_url}/{ip_address}/json/")
    response.raise_for_status()
    data = response.json()
    if data.get("error"):
        raise ValueError(data.get("reason", "ipapi.co lookup failed"))
    return GeoResult(country=data.get("country_name"), city=data.get("city"))


async def enrich(ip_address: str) -> GeoResult | None:
    # Looked up by name from this module's own namespace on every
    # call, not captured as closures, so a test that monkeypatches
    # fetch_from_provider_a or _b actually changes what runs here.
    for provider in (fetch_from_provider_a, fetch_from_provider_b):
        try:
            return await provider(ip_address)
        except Exception:
            continue

    # A dead or slow provider must never be the reason a real lead is
    # lost, degrading to no geo data is the whole point of this chain.
    return None