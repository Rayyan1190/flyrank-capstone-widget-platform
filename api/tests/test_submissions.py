import uuid


async def create_widget_and_get_id(client, widget_type: str, form_fields: dict) -> str:
    # A visitor never authenticates, but a widget must exist first, so
    # each test signs up its own owner just to get a real widget id to submit against.
    email = f"owner-{uuid.uuid4()}@example.com"
    signup_response = await client.post(
        "/auth/signup", json={"email": email, "password": "correct-horse-1"}
    )
    token = signup_response.json()["access_token"]

    create_response = await client.post(
        "/widgets",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "type": widget_type,
            "title": "Test widget",
            "form_fields": form_fields,
            "button_text": "Go",
        },
    )
    return create_response.json()["id"]


async def test_valid_submission_is_accepted(client):
    widget_id = await create_widget_and_get_id(
        client, "signup", {"fields": ["name", "email"]}
    )

    response = await client.post(
        "/submissions",
        json={
            "widget_id": widget_id,
            "form_data": {"name": "Ada Lovelace", "email": "ada@example.com"},
        },
    )
    assert response.status_code == 200


async def test_malformed_submission_is_rejected_with_4xx(client):
    widget_id = await create_widget_and_get_id(
        client, "signup", {"fields": ["name", "email"]}
    )

    # Missing "name" and an invalid email, the signup schema requires both.
    response = await client.post(
        "/submissions",
        json={"widget_id": widget_id, "form_data": {"email": "not-an-email"}},
    )
    assert 400 <= response.status_code < 500
    # A real error body proves it never silently swallowed the failure.
    assert response.json() is not None


async def test_oversized_submission_is_rejected_with_4xx(client):
    widget_id = await create_widget_and_get_id(
        client, "signup", {"fields": ["name", "email"]}
    )

    # Comfortably past the 10,000 byte cap, this must be rejected on
    # size alone, before the field values are even inspected.
    oversized_name = "x" * 50_000
    response = await client.post(
        "/submissions",
        json={
            "widget_id": widget_id,
            "form_data": {"name": oversized_name, "email": "ada@example.com"},
        },
    )
    assert 400 <= response.status_code < 500
    assert response.status_code == 413