import uuid


async def signup_and_get_token(client, email: str) -> str:
    # Each test signs up its own fresh tenant with a random email, this
    # is what keeps tests independent without needing a database reset
    # between runs.
    response = await client.post(
        "/auth/signup", json={"email": email, "password": "correct-horse-1"}
    )
    assert response.status_code == 201
    return response.json()["access_token"]


def auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


async def test_missing_token_returns_401_not_403(client):
    # A missing Authorization header means never authenticated at
    # all, which is 401, not 403 (403 means authenticated but denied,
    # a different situation this endpoint never actually hits).
    response = await client.get("/widgets")
    assert response.status_code == 401


async def test_tenant_can_create_and_read_own_widget(client):
    email = f"owner-{uuid.uuid4()}@example.com"
    token = await signup_and_get_token(client, email)

    create_response = await client.post(
        "/widgets",
        headers=auth_headers(token),
        json={
            "type": "signup",
            "title": "Newsletter signup",
            "form_fields": {"fields": ["name", "email"]},
            "button_text": "Join",
        },
    )
    assert create_response.status_code == 201
    widget_id = create_response.json()["id"]

    get_response = await client.get(f"/widgets/{widget_id}", headers=auth_headers(token))
    assert get_response.status_code == 200
    assert get_response.json()["title"] == "Newsletter signup"


async def test_tenant_cannot_read_or_edit_another_tenants_widget(client):
    owner_email = f"owner-{uuid.uuid4()}@example.com"
    intruder_email = f"intruder-{uuid.uuid4()}@example.com"

    owner_token = await signup_and_get_token(client, owner_email)
    intruder_token = await signup_and_get_token(client, intruder_email)

    create_response = await client.post(
        "/widgets",
        headers=auth_headers(owner_token),
        json={
            "type": "cta_popover",
            "title": "Owner only widget",
            "form_fields": {"fields": ["email"]},
            "button_text": "Notify me",
        },
    )
    widget_id = create_response.json()["id"]

    # The isolation guarantee being proven: a widget id from tenant A
    # must be invisible and unmodifiable to tenant B, not just hidden
    # from listings.
    read_attempt = await client.get(
        f"/widgets/{widget_id}", headers=auth_headers(intruder_token)
    )
    assert read_attempt.status_code == 404

    edit_attempt = await client.patch(
        f"/widgets/{widget_id}",
        headers=auth_headers(intruder_token),
        json={"title": "Hijacked title"},
    )
    assert edit_attempt.status_code == 404
