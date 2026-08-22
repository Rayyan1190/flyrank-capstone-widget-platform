import uuid


async def signup_and_get_token(client, email: str) -> str:
    response = await client.post(
        "/auth/signup", json={"email": email, "password": "correct-horse-1"}
    )
    return response.json()["access_token"]


def auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


async def create_widget_for_token(client, token: str, widget_type: str, form_fields: dict) -> str:
    response = await client.post(
        "/widgets",
        headers=auth_headers(token),
        json={
            "type": widget_type,
            "title": "Dashboard test widget",
            "form_fields": form_fields,
            "button_text": "Go",
        },
    )
    return response.json()["id"]


async def test_dashboard_submissions_are_scoped_to_the_caller_tenant(client):
    owner_token = await signup_and_get_token(client, f"owner-{uuid.uuid4()}@example.com")
    other_token = await signup_and_get_token(client, f"other-{uuid.uuid4()}@example.com")

    widget_id = await create_widget_for_token(
        client, owner_token, "cta_popover", {"fields": ["email"]}
    )
    await client.post(
        "/submissions",
        json={"widget_id": widget_id, "form_data": {"email": "lead@example.com"}},
    )

    owner_body = (
        await client.get("/dashboard/submissions", headers=auth_headers(owner_token))
    ).json()
    assert owner_body["total"] >= 1
    assert all(item["widget_id"] == widget_id for item in owner_body["items"])

    # A brand new tenant that never touched this widget must see
    # nothing, not an empty coincidence but the query filter proving itself.
    other_body = (
        await client.get("/dashboard/submissions", headers=auth_headers(other_token))
    ).json()
    assert other_body["total"] == 0
    assert other_body["items"] == []


async def test_dashboard_stats_are_scoped_to_the_caller_tenant(client):
    owner_token = await signup_and_get_token(client, f"owner-{uuid.uuid4()}@example.com")
    other_token = await signup_and_get_token(client, f"other-{uuid.uuid4()}@example.com")

    widget_id = await create_widget_for_token(
        client, owner_token, "cta_popover", {"fields": ["email"]}
    )
    await client.post(
        "/submissions",
        json={"widget_id": widget_id, "form_data": {"email": "lead@example.com"}},
    )

    owner_stats = (
        await client.get("/dashboard/stats", headers=auth_headers(owner_token))
    ).json()
    assert owner_stats["total_submissions"] >= 1
    assert any(row["widget_id"] == widget_id for row in owner_stats["by_widget"])

    other_stats = (
        await client.get("/dashboard/stats", headers=auth_headers(other_token))
    ).json()
    assert other_stats["total_submissions"] == 0
    assert other_stats["by_widget"] == []