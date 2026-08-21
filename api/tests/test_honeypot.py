from tests.test_geo_fallback import get_latest_submission_for_widget
from tests.test_submissions import create_widget_and_get_id


async def test_honeypot_filled_submission_is_silently_accepted_without_validation(client):
    widget_id = await create_widget_and_get_id(
        client, "signup", {"fields": ["name", "email"]}
    )

    # form_data is deliberately invalid, missing name and a broken
    # email. If the honeypot check truly runs before validation, this
    # still comes back as a plain success instead of a 422.
    response = await client.post(
        "/submissions",
        json={
            "widget_id": widget_id,
            "form_data": {"email": "not-an-email"},
            "honeypot": "http://a-bot-filled-this-field-in.example",
        },
    )
    assert response.status_code == 200

    # Now provable at the database level, persistence exists as of
    # the geo enrichment step, so this must show nothing was ever saved.
    submission = await get_latest_submission_for_widget(widget_id)
    assert submission is None