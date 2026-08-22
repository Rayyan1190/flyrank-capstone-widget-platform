import uuid

from tests.test_dashboard import auth_headers, signup_and_get_token


async def test_widget_response_includes_a_ready_made_embed_snippet(client):
    token = await signup_and_get_token(client, f"owner-{uuid.uuid4()}@example.com")

    response = await client.post(
        "/widgets",
        headers=auth_headers(token),
        json={
            "type": "signup",
            "title": "Newsletter",
            "form_fields": {"fields": ["name", "email"]},
            "button_text": "Join",
        },
    )
    body = response.json()

    # The owner should never have to hand build this string from the
    # raw id themselves, the api hands back the exact line to paste.
    expected = f'<script src="http://localhost:8000/widget.v1.js?id={body["id"]}"></script>'
    assert body["embed_snippet"] == expected