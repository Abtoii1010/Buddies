import requests

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


PLANS = [
    {
        "name": "Buddies Standard",
        "amount": 1499,
        "currency": "USD",
        "interval": "monthly",
        "description": "Buddies Standard monthly subscription",
        "setting": "PAYSTACK_STANDARD_PLAN_CODE",
    },
    {
        "name": "Buddies Premium",
        "amount": 2999,
        "currency": "USD",
        "interval": "monthly",
        "description": "Buddies Premium monthly subscription",
        "setting": "PAYSTACK_PREMIUM_PLAN_CODE",
    },
]


class Command(BaseCommand):

    help = "Create Buddies monthly Paystack plans"

    def handle(self, *args, **options):

        secret_key = settings.PAYSTACK_SECRET_KEY

        if not secret_key:
            raise CommandError(
                "PAYSTACK_SECRET_KEY is missing."
            )

        headers = {
            "Authorization": f"Bearer {secret_key}",
            "Content-Type": "application/json",
        }

        for plan in PLANS:

            payload = {
                "name": plan["name"],
                "amount": plan["amount"],
                "currency": plan["currency"],
                "interval": plan["interval"],
                "description": plan["description"],
                "send_invoices": True,
                "send_sms": False,
            }

            response = requests.post(
                f"{settings.PAYSTACK_BASE_URL}/plan",
                headers=headers,
                json=payload,
                timeout=30,
            )

            try:
                result = response.json()
            except ValueError:
                raise CommandError(
                    "Paystack returned an invalid response."
                )

            if response.status_code not in (200, 201):
                raise CommandError(
                    f"Could not create {plan['name']}: "
                    f"{result.get('message', 'Unknown error')}"
                )

            if not result.get("status"):
                raise CommandError(
                    f"Paystack rejected {plan['name']}."
                )

            plan_code = result["data"]["plan_code"]

            self.stdout.write(
                self.style.SUCCESS(
                    f"{plan['name']} created successfully."
                )
            )

            self.stdout.write(
                f"Plan code: {plan_code}"
            )