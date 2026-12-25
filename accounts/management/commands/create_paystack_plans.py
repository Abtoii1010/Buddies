import requests

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


PLANS = [
    {
        "name": "Buddies Standard",
        "amount": 1_400_000,  # ₦14,000 in kobo
        "currency": "NGN",
        "interval": "monthly",
        "description": "Buddies Standard monthly subscription",
        "setting": "PAYSTACK_STANDARD_PLAN_CODE",
    },
    {
        "name": "Buddies Premium",
        "amount": 2_800_000,  # ₦28,000 in kobo
        "currency": "NGN",
        "interval": "monthly",
        "description": "Buddies Premium monthly subscription",
        "setting": "PAYSTACK_PREMIUM_PLAN_CODE",
    },
]


class Command(BaseCommand):

    help = "Create Buddies monthly Paystack NGN test plans"

    def handle(self, *args, **options):

        secret_key = settings.PAYSTACK_SECRET_KEY

        if not secret_key:
            raise CommandError(
                "PAYSTACK_SECRET_KEY is missing."
            )

        if not secret_key.startswith("sk_test_"):
            raise CommandError(
                "This command only supports Paystack TEST keys. "
                "Live plan creation is disabled."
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

            try:
                response = requests.post(
                    f"{settings.PAYSTACK_BASE_URL}/plan",
                    headers=headers,
                    json=payload,
                    timeout=30,
                )

                result = response.json()

            except requests.RequestException as error:
                raise CommandError(
                    f"Paystack connection failed: {error}"
                )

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
                    f"Paystack rejected {plan['name']}: "
                    f"{result.get('message', 'Unknown error')}"
                )

            data = result.get("data", {})
            plan_code = data.get("plan_code")

            if not plan_code:
                raise CommandError(
                    f"Paystack did not return a plan code "
                    f"for {plan['name']}."
                )

            self.stdout.write(
                self.style.SUCCESS(
                    f"{plan['name']} created successfully."
                )
            )

            self.stdout.write(
                f"Plan code: {plan_code}"
            )

            self.stdout.write(
                self.style.WARNING(
                    f"Add this to your environment as "
                    f"{plan['setting']}={plan_code}"
                )
            )
