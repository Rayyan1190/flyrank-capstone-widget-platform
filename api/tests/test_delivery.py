async def test_widget_script_is_served_with_a_long_immutable_cache_header(client):
    response = await client.get("/widget.v1.js")

    assert response.status_code == 200
    cache_control = response.headers["cache-control"]
    # The url itself is versioned, so this exact response can be
    # cached as if it will never change, that is what immutable proves here.
    assert "max-age=31536000" in cache_control
    assert "immutable" in cache_control
    assert "function" in response.text