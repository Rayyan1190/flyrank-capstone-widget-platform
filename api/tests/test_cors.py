async def test_preflight_allows_configured_origin_on_submissions(client):
    # This is what a browser sends automatically before the real POST,
    # asking permission, the real request never leaves the browser if
    # this response does not grant it.
    response = await client.request(
        "OPTIONS",
        "/submissions",
        headers={
            "Origin": "http://localhost:5500",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5500"
    assert "POST" in response.headers["access-control-allow-methods"]


async def test_preflight_rejects_a_disallowed_origin(client):
    # A page from an origin never configured in CORS_ALLOWED_ORIGINS
    # must not be granted access, this is the negative case proving
    # the allow list is actually enforced, not just present.
    response = await client.request(
        "OPTIONS",
        "/submissions",
        headers={
            "Origin": "http://evil.example.com",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert "access-control-allow-origin" not in response.headers