import asyncio

from app.config import settings
from app.core.security import hash_password
from app.database import AsyncSessionLocal
from app.models.submission import SubmissionStatus
from app.models.widget import WidgetType
from app.repositories import submission_repository, tenant_repository, widget_repository

DEMO_EMAIL = "demo@flyrank.dev"
DEMO_PASSWORD = "demo-password-123"


async def seed() -> None:
    async with AsyncSessionLocal() as session:
        existing = await tenant_repository.get_by_email(session, DEMO_EMAIL)
        if existing is not None:
            # Re-running the seed must never create duplicate demo
            # data, this is the one guard that makes that safe.
            print(f"Demo tenant {DEMO_EMAIL} already exists, skipping seed.")
            return

        tenant = await tenant_repository.create(
            session, DEMO_EMAIL, hash_password(DEMO_PASSWORD)
        )

        signup_widget = await widget_repository.create(
            session,
            tenant.id,
            type=WidgetType.SIGNUP,
            title="Join our newsletter",
            description="Get product updates once a week.",
            form_fields={"fields": ["name", "email"]},
            button_text="Sign up",
            display_options=None,
        )

        cta_widget = await widget_repository.create(
            session,
            tenant.id,
            type=WidgetType.CTA_POPOVER,
            title="Get a free demo",
            description=None,
            form_fields={"fields": ["email"]},
            button_text="Notify me",
            display_options=None,
        )

        # Written directly through the repository rather than the real
        # submission flow, so seeding is fast and deterministic instead
        # of depending on live geo lookups or sending a burst of real emails.
        sample_submissions = [
            (signup_widget, {"name": "Ada Lovelace", "email": "ada@example.com"},
             "203.0.113.10", "United States", "New York", SubmissionStatus.VALID),
            (signup_widget, {"name": "Grace Hopper", "email": "grace@example.com"},
             "203.0.113.11", "United Kingdom", "London", SubmissionStatus.VALID),
            (cta_widget, {"email": "linus@example.com"},
             "203.0.113.12", "Canada", "Toronto", SubmissionStatus.VALID),
            (cta_widget, {"email": "margaret@example.com"},
             "203.0.113.13", None, None, SubmissionStatus.VALID),
            # One spam row on purpose, so the dashboard's spam blocked
            # count is not zero, proving the honeypot's effect is visible.
            (signup_widget, {"name": "Bot", "email": "bot@example.com"},
             "203.0.113.99", None, None, SubmissionStatus.SPAM),
        ]

        for widget, form_data, ip, country, city, status in sample_submissions:
            await submission_repository.create(
                session,
                widget_id=widget.id,
                tenant_id=tenant.id,
                form_data=form_data,
                ip_address=ip,
                geo_country=country,
                geo_city=city,
                status=status,
            )

        await session.commit()

        print(f"Demo tenant created: {DEMO_EMAIL} / {DEMO_PASSWORD}")
        print(f"Signup widget embed snippet:")
        print(f'  <script src="{settings.public_api_base_url}/widget.v1.js?id={signup_widget.id}"></script>')
        print(f"CTA popover widget embed snippet:")
        print(f'  <script src="{settings.public_api_base_url}/widget.v1.js?id={cta_widget.id}"></script>')
        print(f"Seeded {len(sample_submissions)} sample submissions.")


if __name__ == "__main__":
    asyncio.run(seed())