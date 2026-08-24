import uuid

from sqlalchemy import select

from app.database import AsyncSessionLocal
from app.models.submission import Submission
from tests.test_submissions import create_widget_and_get_id


async def count_submissions_for_widget(widget_id: str) -> int:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Submission).where(Submission.widget_id == widget_id)
        )
        return len(result.scalars().all())


async def test_retried_submission_with_same_key_creates_only_one_row(client):
    widget_id = await create_widget_and_get_id(
        client, "cta_popover", {"fields": ["email"]}
    )
    key = str(uuid.uuid4())

    first = await client.post(
        "/submissions",
        json={
            "widget_id": widget_id,
            "form_data": {"email": "ada@example.com"},
            "idempotency_key": key,
        },
    )
    assert first.status_code == 200

    # Simulates a client retry, same key, same widget, as if the
    # first response never reached the visitor's browser.
    second = await client.post(
        "/submissions",
        json={
            "widget_id": widget_id,
            "form_data": {"email": "ada@example.com"},
            "idempotency_key": key,
        },
    )
    assert second.status_code == 200

    assert await count_submissions_for_widget(widget_id) == 1


async def test_submissions_without_a_key_are_never_deduplicated(client):
    widget_id = await create_widget_and_get_id(
        client, "cta_popover", {"fields": ["email"]}
    )

    # No idempotency_key on either call, these are two genuinely
    # separate submissions and both must be stored.
    await client.post(
        "/submissions",
        json={"widget_id": widget_id, "form_data": {"email": "one@example.com"}},
    )
    await client.post(
        "/submissions",
        json={"widget_id": widget_id, "form_data": {"email": "two@example.com"}},
    )

    assert await count_submissions_for_widget(widget_id) == 2