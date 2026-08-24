from app.services import email_service, submission_service
from tests.test_geo_fallback import get_latest_submission_for_widget
from tests.test_submissions import create_widget_and_get_id


async def test_confirmation_email_failure_does_not_block_the_submission(client, monkeypatch):
    call_count = 0

    def raise_smtp_error(to_email: str, widget_title: str) -> None:
        nonlocal call_count
        call_count += 1
        raise RuntimeError("Mailpit is unreachable")

    monkeypatch.setattr(email_service, "send_confirmation", raise_smtp_error)

    widget_id = await create_widget_and_get_id(
        client, "cta_popover", {"fields": ["email"]}
    )
    response = await client.post(
        "/submissions",
        json={"widget_id": widget_id, "form_data": {"email": "ada@example.com"}},
    )
    # A broken email side effect must never turn a real submission
    # into a failed request.
    assert response.status_code == 200

    submission = await get_latest_submission_for_widget(widget_id)
    assert submission is not None

    # Proves the retry loop actually ran the configured number of
    # times before giving up, not just that one failure was swallowed.
    assert call_count == submission_service.EMAIL_MAX_ATTEMPTS