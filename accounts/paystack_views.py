import json
import uuid
from decimal import Decimal
from datetime import timedelta

import requests

from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_POST
from django.views.decorators.csrf import csrf_protect
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.utils import timezone

from .models import Profile, SubscriptionPayment


# ==========================================
# BUDDIES PRICING
# ==========================================

PLAN_DISPLAY_PRICES = {
    "standard": Decimal("14.99"),
    "premium": Decimal("29.99"),
}

PLAN_TEST_PRICES = {
    "standard": Decimal("15000.00"),
    "premium": Decimal("30000.00"),
}

PLAN_DETAILS = {
    "standard": {
        "name": "Standard",
        "messages": 100,
        "companions": 3,
    },
    "premium": {
        "name": "Premium",
        "messages": 250,
        "companions": None,
    },
}


# ==========================================
# CURRENCY CONFIGURATION
# ==========================================

DISPLAY_CURRENCY = "USD"

PAYMENT_CURRENCY = getattr(
    settings,
    "PAYSTACK_CURRENCY",
    "NGN"
)


# ==========================================
# PAYSTACK HEADERS
# ==========================================

def paystack_headers():

    secret = settings.PAYSTACK_SECRET_KEY

    if not secret:
        raise ValueError("Paystack secret key is missing.")

    # TEST MODE ONLY
    if not secret.startswith("sk_test_"):
        raise ValueError(
            "Only Paystack test keys are permitted "
            "in this testing configuration."
        )

    return {
        "Authorization": f"Bearer {secret}",
        "Content-Type": "application/json",
    }


# ==========================================
# GET SUBSCRIPTION PRICES
# ==========================================

@require_GET
@login_required
def subscription_prices(request):

    return JsonResponse({
        "success": True,
        "displayCurrency": DISPLAY_CURRENCY,
        "paymentCurrency": PAYMENT_CURRENCY,

        "plans": {
            plan: {
                "name": PLAN_DETAILS[plan]["name"],
                "displayPrice": str(PLAN_DISPLAY_PRICES[plan]),
                "displayCurrency": DISPLAY_CURRENCY,
                "testPrice": str(PLAN_TEST_PRICES[plan]),
                "testCurrency": PAYMENT_CURRENCY,
                "messages": PLAN_DETAILS[plan]["messages"],
                "companions": PLAN_DETAILS[plan]["companions"],
            }
            for plan in PLAN_DETAILS
        }
    })


# ==========================================
# INITIALIZE PAYMENT
# ==========================================

@login_required
@require_POST
@csrf_protect
def initialize_payment(request):

    try:

        data = json.loads(request.body)

        if not isinstance(data, dict):
            return JsonResponse({
                "success": False,
                "message": "Invalid request."
            }, status=400)

        plan = data.get("plan", "").lower()

        if plan not in PLAN_TEST_PRICES:
            return JsonResponse({
                "success": False,
                "message": "Invalid subscription plan."
            }, status=400)

        if PAYMENT_CURRENCY != "NGN":
            return JsonResponse({
                "success": False,
                "message": "Testing payments must use NGN."
            }, status=503)

        headers = paystack_headers()

        amount = PLAN_TEST_PRICES[plan]
        amount_in_kobo = int(amount * 100)

        reference = "BUDDIES-" + uuid.uuid4().hex.upper()

        payment = SubscriptionPayment.objects.create(
            user=request.user,
            plan=plan,
            amount=amount,
            currency=PAYMENT_CURRENCY,
            transaction_reference=reference,
            status="pending",
        )

        payload = {
            "email": request.user.email,
            "amount": amount_in_kobo,
            "currency": PAYMENT_CURRENCY,
            "reference": reference,

            "callback_url": getattr(
                settings,
                "PAYSTACK_CALLBACK_URL",
                ""
            ),

            "metadata": {
                "user_id": request.user.id,
                "plan": plan,
                "product": "Buddies Subscription",
            }
        }

        response = requests.post(
            f"{settings.PAYSTACK_BASE_URL}/transaction/initialize",
            headers=headers,
            json=payload,
            timeout=30,
        )

        result = response.json()

        if response.status_code != 200 or not result.get("status"):

            payment.status = "failed"
            payment.save(update_fields=["status"])

            return JsonResponse({
                "success": False,
                "message": result.get(
                    "message",
                    "Payment initialization failed."
                )
            }, status=400)

        payment_url = result["data"].get("authorization_url")

        if not payment_url:

            payment.status = "failed"
            payment.save(update_fields=["status"])

            return JsonResponse({
                "success": False,
                "message": "Paystack returned an invalid payment URL."
            }, status=502)

        return JsonResponse({
            "success": True,
            "authorization_url": payment_url,
            "reference": reference,
            "amount": str(amount),
            "currency": PAYMENT_CURRENCY,
            "displayPrice": str(PLAN_DISPLAY_PRICES[plan]),
            "displayCurrency": DISPLAY_CURRENCY,
        })

    except (ValueError, json.JSONDecodeError):

        return JsonResponse({
            "success": False,
            "message": "Invalid payment request or configuration."
        }, status=400)

    except requests.RequestException:

        return JsonResponse({
            "success": False,
            "message": "Unable to connect to Paystack."
        }, status=503)

    except Exception as error:

        print("PAYSTACK INITIALIZATION ERROR:", error)

        return JsonResponse({
            "success": False,
            "message": "Unable to initialize payment."
        }, status=500)


# ==========================================
# VERIFY PAYMENT
# ==========================================

@login_required
@require_POST
@csrf_protect
def verify_payment(request):

    try:

        data = json.loads(request.body)

        if not isinstance(data, dict):
            return JsonResponse({
                "success": False,
                "message": "Invalid request."
            }, status=400)

        reference = data.get("reference", "").strip()

        if not reference:
            return JsonResponse({
                "success": False,
                "message": "Payment reference is required."
            }, status=400)

        payment = SubscriptionPayment.objects.get(
            user=request.user,
            transaction_reference=reference
        )

        if payment.status == "successful":
            return JsonResponse({
                "success": True,
                "message": "Payment already verified.",
                "plan": payment.plan,
            })

        if payment.status != "pending":
            return JsonResponse({
                "success": False,
                "message": "This payment cannot be verified."
            }, status=400)

        headers = paystack_headers()

        response = requests.get(
            f"{settings.PAYSTACK_BASE_URL}/transaction/verify/{reference}",
            headers=headers,
            timeout=30,
        )

        result = response.json()

        if response.status_code != 200 or not result.get("status"):
            return JsonResponse({
                "success": False,
                "message": "Unable to verify payment."
            }, status=400)

        transaction_data = result.get("data", {})

        # CHECK TRANSACTION STATUS

        if transaction_data.get("status") != "success":

            payment.status = "failed"
            payment.save(update_fields=["status"])

            return JsonResponse({
                "success": False,
                "message": "Payment was not successful."
            }, status=400)

        # CHECK REFERENCE

        if transaction_data.get("reference") != reference:
            return JsonResponse({
                "success": False,
                "message": "Invalid payment reference."
            }, status=400)

        # CHECK AMOUNT

        expected_amount = int(payment.amount * 100)

        if transaction_data.get("amount") != expected_amount:
            return JsonResponse({
                "success": False,
                "message": "Payment amount does not match."
            }, status=400)

        # CHECK CURRENCY

        if transaction_data.get("currency") != payment.currency:
            return JsonResponse({
                "success": False,
                "message": "Payment currency does not match."
            }, status=400)

        # CHECK CUSTOMER EMAIL

        customer_email = (
            transaction_data.get("customer", {}).get("email", "")
        ).lower()

        if customer_email != request.user.email.lower():
            return JsonResponse({
                "success": False,
                "message": "Payment customer does not match."
            }, status=400)

        # ACTIVATE SUBSCRIPTION

        with transaction.atomic():

            payment = SubscriptionPayment.objects.select_for_update().get(
                id=payment.id
            )

            if payment.status == "successful":
                return JsonResponse({
                    "success": True,
                    "message": "Payment already verified.",
                    "plan": payment.plan,
                })

            if payment.status != "pending":
                return JsonResponse({
                    "success": False,
                    "message": "Payment is no longer pending."
                }, status=400)

            payment.status = "successful"
            payment.save(update_fields=["status"])

            profile, created = Profile.objects.select_for_update().get_or_create(
                user=request.user
            )

            now = timezone.now()

            profile.plan = payment.plan
            profile.subscription_status = "active"
            profile.subscription_started_at = now
            profile.subscription_expires_at = (
                now + timedelta(days=30)
            )

            profile.save(update_fields=[
                "plan",
                "subscription_status",
                "subscription_started_at",
                "subscription_expires_at",
            ])

        return JsonResponse({
            "success": True,
            "message": "Payment verified successfully.",
            "plan": payment.plan,
            "planName": PLAN_DETAILS[payment.plan]["name"],
            "expiresAt": profile.subscription_expires_at.isoformat(),
        })

    except SubscriptionPayment.DoesNotExist:

        return JsonResponse({
            "success": False,
            "message": "Payment record not found."
        }, status=404)

    except (ValueError, json.JSONDecodeError):

        return JsonResponse({
            "success": False,
            "message": "Invalid request."
        }, status=400)

    except requests.RequestException:

        return JsonResponse({
            "success": False,
            "message": "Unable to contact Paystack."
        }, status=503)

    except Exception as error:

        print("PAYSTACK VERIFICATION ERROR:", error)

        return JsonResponse({
            "success": False,
            "message": "Payment verification failed."
        }, status=500)