from tests.test_submissions import create_widget_and_get_id


async def test_widget_config_is_public_safe_and_small_with_short_cache(client):
    widget_id = await create_widget_and_get_id(
        client, "signup", {"fields": ["name", "email"]}
    )

    response = await client.get(f"/widgets/{widget_id}/config")

    assert response.status_code == 200
    assert "max-age=60" in response.headers["cache-control"]

    body = response.json()
    # Proves the response_model filtering actually works, not just
    # that these fields were left out of the test's own assertions.
    assert "tenant_id" not in body
    assert "created_at" not in body
    assert body["type"] == "signup"

    # A generous upper bound, not a tight one, this exists to catch
    # something like an accidental full widget dump, not to micro
    # optimize exact byte counts.
    assert len(response.content) < 2000