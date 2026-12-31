import json
import uuid
import hashlib
import hmac
import time
import calendar

import requests

from decimal import Decimal
from datetime import timedelta

from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_POST
from django.views.decorators.csrf import csrf_protect, csrf_exempt
from django.contrib.auth.decorators import login_required
from django.db import transaction, IntegrityError
from django.utils import timezone
from django.contrib.auth.models import User

from .payment_subscription_engine import (
    PAID_PLANS,
    get_payment_plan_code,
    resolve_payment_plan,
    get_display_price,
    get_test_payment_price,
    get_all_payment_plans,
    resolve_renewal_plan,
    validate_payment_amount,
    get_payment_capabilities,
)

from .models import (
    Profile,
    SubscriptionPayment,
    PaystackWebhookEvent,
)


# ==========================================
# BUDDIES PRICING
# ==========================================

PLAN_DISPLAY_PRICES = {
    plan: get_display_price(plan)
    for plan in PAID_PLANS
}

PLAN_TEST_PRICES = {
    plan: get_test_payment_price(plan)
    for plan in PAID_PLANS
}


PLAN_DETAILS = get_all_payment_plans()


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

    if not secret.startswith("sk_test_"):
        raise ValueError(
            "Only Paystack test keys are permitted."
        )

    return {
        "Authorization": f"Bearer {secret}",
        "Content-Type": "application/json",
    }


# ==========================================
# PLAN HELPERS
# ==========================================

def get_plan_code(plan):

    return get_payment_plan_code(plan)


def get_plan_from_code(plan_code):

    return resolve_payment_plan(plan_code)


# ==========================================
# CALENDAR MONTH HELPER
# ==========================================

def add_calendar_month(value):

    next_month = value.month + 1
    next_year = value.year

    if next_month > 12:
        next_month = 1
        next_year += 1

    # Paystack bills customers created on days 29-31
    # on the 28th of subsequent months.

    day = min(value.day, 28)

    return value.replace(
        year=next_year,
        month=next_month,
        day=day
    )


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
# INITIALIZE RECURRING PAYMENT
# ==========================================

@login_required
@require_POST
@csrf_protect
def initialize_payment(request):

    payment = None

    try:

        data = json.loads(request.body)

        if not isinstance(data, dict):
            return JsonResponse({
                "success": False,
                "message": "Invalid request."
            }, status=400)

        plan = data.get("plan", "")

        if not isinstance(plan, str):
            return JsonResponse({
                "success": False,
                "message": "Invalid subscription plan."
            }, status=400)

        plan = plan.lower().strip()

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

        plan_code = get_plan_code(plan)

        if not plan_code:
            return JsonResponse({
                "success": False,
                "message": "The selected Paystack plan is not configured."
            }, status=503)

        headers = paystack_headers()

        amount = PLAN_TEST_PRICES[plan]
        amount_in_kobo = int(amount * 100)

        reference = (
            "BUDDIES-" + uuid.uuid4().hex.upper()
        )

        payment = SubscriptionPayment.objects.create(
            user=request.user,
            plan=plan,
            amount=amount,
            currency=PAYMENT_CURRENCY,
            transaction_reference=reference,
            description=(
                f"Buddies {PLAN_DETAILS[plan]['name']} "
                "monthly subscription"
            ),
            status="pending",
        )

        payload = {
            "email": request.user.email,
            "amount": amount_in_kobo,
            "currency": PAYMENT_CURRENCY,
            "reference": reference,
            "plan": plan_code,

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

        try:
            result = response.json()
        except ValueError:
            result = {}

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

        payment_url = result.get(
            "data", {}
        ).get("authorization_url")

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

        if payment:
            payment.status = "failed"
            payment.save(update_fields=["status"])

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
# ACTIVATE VERIFIED PAYMENT
# ==========================================

def activate_verified_payment(payment, transaction_data):

    now = timezone.now()

    profile, created = (
        Profile.objects.select_for_update().get_or_create(
            user=payment.user
        )
    )

    if (
        profile.subscription_status in ("active", "cancelled")
        and profile.plan == payment.plan
        and profile.subscription_expires_at
        and profile.subscription_expires_at > now
    ):
        period_start = profile.subscription_expires_at
    else:
        period_start = now

    expiry = add_calendar_month(period_start)

    payment.status = "successful"

    payment.billing_period_start = period_start
    payment.billing_period_end = expiry

    payment.paystack_transaction_id = str(
        transaction_data.get("id", "")
    )

    subscription_data = transaction_data.get(
        "subscription",
        {}
    )

    if isinstance(subscription_data, dict):

        payment.paystack_subscription_code = (
            subscription_data.get(
                "subscription_code",
                ""
            )
        )

    payment.save(update_fields=[
        "status",
        "billing_period_start",
        "billing_period_end",
        "paystack_transaction_id",
        "paystack_subscription_code",
    ])

    profile.plan = payment.plan
    profile.subscription_status = "active"

    if not profile.subscription_started_at:
        profile.subscription_started_at = now

    profile.subscription_expires_at = expiry

    profile.subscription_currency = payment.currency
    profile.subscription_amount = payment.amount

    profile.cancel_at_period_end = False
    profile.subscription_cancelled_at = None

    if isinstance(subscription_data, dict):

        profile.paystack_subscription_code = (
            subscription_data.get(
                "subscription_code",
                profile.paystack_subscription_code
            )
        )

        profile.paystack_email_token = (
            subscription_data.get(
                "email_token",
                profile.paystack_email_token
            )
        )

    customer = transaction_data.get("customer", {})

    if isinstance(customer, dict):

        profile.paystack_customer_code = (
            customer.get(
                "customer_code",
                profile.paystack_customer_code
            )
        )

    profile.paystack_plan_code = (
        get_plan_code(payment.plan)
    )

    profile.save()

    return profile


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

        reference = data.get("reference", "")

        if not isinstance(reference, str):
            return JsonResponse({
                "success": False,
                "message": "Invalid payment reference."
            }, status=400)

        reference = reference.strip()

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
            (
                f"{settings.PAYSTACK_BASE_URL}"
                f"/transaction/verify/{reference}"
            ),
            headers=headers,
            timeout=30,
        )

        try:
            result = response.json()
        except ValueError:
            result = {}

        if response.status_code != 200 or not result.get("status"):
            return JsonResponse({
                "success": False,
                "message": "Unable to verify payment."
            }, status=400)

        transaction_data = result.get("data", {})

        if transaction_data.get("status") != "success":

            payment.status = "failed"
            payment.save(update_fields=["status"])

            return JsonResponse({
                "success": False,
                "message": "Payment was not successful."
            }, status=400)

        if transaction_data.get("reference") != reference:
            return JsonResponse({
                "success": False,
                "message": "Invalid payment reference."
            }, status=400)

        if not validate_payment_amount(
            payment.amount,
            transaction_data.get("amount"),
        ):
            return JsonResponse({
                "success": False,
                "message": "Payment amount does not match."
            }, status=400)

        if transaction_data.get("currency") != payment.currency:
            return JsonResponse({
                "success": False,
                "message": "Payment currency does not match."
            }, status=400)

        customer_email = (
            transaction_data.get("customer", {})
            .get("email", "")
            .lower()
        )

        if customer_email != request.user.email.lower():
            return JsonResponse({
                "success": False,
                "message": "Payment customer does not match."
            }, status=400)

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

            profile = activate_verified_payment(
                payment,
                transaction_data
            )

        return JsonResponse({
            "success": True,
            "message": "Payment verified successfully.",
            "plan": payment.plan,
            "planName": PLAN_DETAILS[payment.plan]["name"],
            "expiresAt": profile.subscription_expires_at.isoformat(),

            **get_payment_capabilities(profile),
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


# ==========================================
# WEBHOOK SIGNATURE VERIFICATION
# ==========================================

def verify_paystack_webhook_signature(request):

    raw_body = request.body

    webhook_secret = getattr(
        settings,
        "PAYSTACK_WEBHOOK_SECRET",
        ""
    )

    new_signature = request.headers.get(
        "Paystack-Signature",
        ""
    )

    if webhook_secret and new_signature:

        timestamp = None
        signatures = []

        for part in new_signature.split(","):

            key, separator, value = part.partition("=")

            if not separator:
                continue

            key = key.strip()
            value = value.strip()

            if key == "t":
                timestamp = value

            elif key == "v1":

                _, separator, signature = value.partition(":")

                if separator:
                    signatures.append(signature)

        if not timestamp or not timestamp.isdigit():
            return False

        if abs(time.time() - int(timestamp)) > 300:
            return False

        message = (
            timestamp.encode("ascii")
            + b"."
            + raw_body
        )

        expected = hmac.new(
            webhook_secret.encode("utf-8"),
            message,
            hashlib.sha512
        ).hexdigest()

        return any(
            hmac.compare_digest(expected, signature)
            for signature in signatures
        )

    legacy_signature = request.headers.get(
        "x-paystack-signature",
        ""
    )

    secret = getattr(
        settings,
        "PAYSTACK_SECRET_KEY",
        ""
    )

    if not secret or not secret.startswith("sk_test_"):
        return False

    expected = hmac.new(
        secret.encode("utf-8"),
        raw_body,
        hashlib.sha512
    ).hexdigest()

    return (
        len(legacy_signature) == 128
        and hmac.compare_digest(
            expected,
            legacy_signature
        )
    )


# ==========================================
# FIND PROFILE FROM SUBSCRIPTION
# ==========================================
def find_profile_from_subscription(data):
    """
    Match only the exact Paystack subscription code.
    Never identify a subscription using email alone.
    Must be called inside transaction.atomic().
    """

    if not isinstance(data, dict):
        return None

    subscription = data.get("subscription", {})

    if not isinstance(subscription, dict):
        subscription = {}

    subscription_code = (
        subscription.get("subscription_code")
        or data.get("subscription_code")
        or ""
    )

    if not subscription_code:
        return None

    profile = (
        Profile.objects.select_for_update()
        .filter(
            paystack_subscription_code=subscription_code
        )
        .first()
    )

    if not profile:
        return None

    customer = data.get("customer", {})

    if not isinstance(customer, dict):
        customer = {}

    customer_code = customer.get("customer_code", "")

    if (
        customer_code
        and customer_code != profile.paystack_customer_code
    ):
        return None

    email = customer.get("email", "").strip().lower()

    if (
        email
        and email != profile.user.email.strip().lower()
    ):
        return None

    return profile

# ==========================================
# SAVE SUBSCRIPTION DETAILS
# ==========================================

def handle_subscription_created(data):

    if not isinstance(data, dict):
        raise ValueError("Invalid subscription data.")

    customer = data.get("customer", {})
    plan_data = data.get("plan", {})

    if not isinstance(customer, dict):
        raise ValueError("Invalid subscription customer.")

    if not isinstance(plan_data, dict):
        raise ValueError("Invalid subscription plan.")

    email = customer.get("email", "").strip()

    if not email:
        raise ValueError("Subscription customer email missing.")

    plan_code = plan_data.get("plan_code", "")

    plan = get_plan_from_code(plan_code)

    if not plan:
        raise ValueError("Unknown Paystack subscription plan.")

    subscription_code = data.get(
        "subscription_code",
        ""
    )

    email_token = data.get(
        "email_token",
        ""
    )

    customer_code = customer.get(
        "customer_code",
        ""
    )

    if not subscription_code or not customer_code:
        raise ValueError("Subscription identifiers are missing.")

    user = User.objects.filter(
        email__iexact=email
    ).first()

    if not user:
        raise ValueError("Subscription user not found.")

    with transaction.atomic():

        profile, created = Profile.objects.select_for_update().get_or_create(
            user=user
        )

        # Do not overwrite a different active subscription
        # with an unrelated Paystack subscription.

        if (
            profile.paystack_subscription_code
            and profile.paystack_subscription_code != subscription_code
            and profile.subscription_status == "active"
            and profile.subscription_expires_at
            and profile.subscription_expires_at > timezone.now()
        ):
            raise ValueError(
                "Another active subscription already exists."
            )

        profile.paystack_subscription_code = subscription_code
        profile.paystack_email_token = email_token
        profile.paystack_customer_code = customer_code
        profile.paystack_plan_code = plan_code

        # The successful charge event activates access.
        # This event only stores subscription identifiers.

        profile.save(update_fields=[
            "paystack_subscription_code",
            "paystack_email_token",
            "paystack_customer_code",
            "paystack_plan_code",
        ])


# ==========================================
# PROCESS INITIAL PAYMENT OR RENEWAL
# ==========================================

def handle_successful_charge(data):

    reference = data.get("reference", "")

    if not reference:
        raise ValueError("Transaction reference missing.")

    if data.get("status") != "success":
        raise ValueError("Unsuccessful charge.")

    currency = data.get("currency", "")

    amount = data.get("amount")

    if not isinstance(amount, int):
        raise ValueError("Invalid transaction amount.")

    customer = data.get("customer", {})

    if not isinstance(customer, dict):
        raise ValueError("Invalid transaction customer.")

    customer_email = customer.get(
        "email",
        ""
    ).strip().lower()

    if not customer_email:
        raise ValueError("Customer email missing.")

    with transaction.atomic():

        # First, check whether this is an initial purchase.

        payment = (
            SubscriptionPayment.objects
            .select_for_update()
            .filter(
                transaction_reference=reference,
                payment_provider="paystack"
            )
            .first()
        )

        if payment:

            if payment.status == "successful":
                return

            if payment.status != "pending":
                raise ValueError("Payment is not pending.")

            if payment.user.email.lower() != customer_email:
                raise ValueError("Customer email mismatch.")

            if payment.currency != currency:
                raise ValueError("Payment currency mismatch.")

            if not validate_payment_amount(
                payment.amount,
                amount,
            ):
                raise ValueError("Payment amount mismatch.")

            activate_verified_payment(
                payment,
                data
            )

            return

        # No pending payment means this may be a renewal.

        profile = find_profile_from_subscription(data)

        if not profile:
            raise ValueError(
                "No matching subscription profile was found."
            )

        if profile.user.email.lower() != customer_email:
            raise ValueError("Renewal customer mismatch.")

        renewal_plan = resolve_renewal_plan(profile)

        if renewal_plan not in PAID_PLANS:
            raise ValueError(
                "Unable to resolve the purchased subscription plan."
            )

        if profile.subscription_currency != currency:
            raise ValueError("Renewal currency mismatch.")

        if not validate_payment_amount(
            profile.subscription_amount,
            amount,
        ):
            raise ValueError("Renewal amount mismatch.")

        subscription = data.get("subscription", {})

        if not isinstance(subscription, dict):
            subscription = {}

        subscription_code = subscription.get(
            "subscription_code",
            ""
        )

        if (
            profile.paystack_subscription_code
            and subscription_code
            and profile.paystack_subscription_code != subscription_code
        ):
            raise ValueError("Subscription code mismatch.")

        if (
            not profile.paystack_subscription_code
            and not subscription_code
        ):
            raise ValueError("Subscription cannot be verified.")

        # A unique transaction reference prevents
        # the same renewal from being recorded twice.

        existing = SubscriptionPayment.objects.filter(
            transaction_reference=reference
        ).exists()

        if existing:
            return

        now = timezone.now()

        if (
            profile.subscription_expires_at
            and profile.subscription_expires_at > now
        ):
            period_start = profile.subscription_expires_at
        else:
            period_start = now

        period_end = add_calendar_month(period_start)

        renewal = SubscriptionPayment.objects.create(
            user=profile.user,
            plan=renewal_plan,
            amount=profile.subscription_amount,
            currency=currency,
            payment_provider="paystack",
            transaction_reference=reference,
            paystack_transaction_id=str(
                data.get("id", "")
            ),
            paystack_subscription_code=(
                subscription_code
                or profile.paystack_subscription_code
            ),
            description="Buddies monthly subscription renewal",
            billing_period_start=period_start,
            billing_period_end=period_end,
            status="successful",
        )

        profile.plan = renewal_plan
        profile.subscription_expires_at = period_end
        profile.subscription_status = "active"

        profile.cancel_at_period_end = False
        profile.subscription_cancelled_at = None

        profile.save(update_fields=[
            "plan",
            "subscription_expires_at",
            "subscription_status",
            "cancel_at_period_end",
            "subscription_cancelled_at",
        ])


# ==========================================
# FAILED INVOICE
# ==========================================
# ==========================================
# FAILED INVOICE
# ==========================================

def handle_failed_invoice(data):

    if not isinstance(data, dict):
        raise ValueError("Invalid invoice data.")

    with transaction.atomic():

        profile = find_profile_from_subscription(data)

        if not profile:
            raise ValueError(
                "Failed invoice subscription was not recognised."
            )

        # Preserve access until the existing paid expiry date.
        return


@login_required
@require_POST
@csrf_protect
def cancel_subscription(request):

    try:
        with transaction.atomic():

            profile = Profile.objects.select_for_update().get(
                user=request.user
            )

            now = timezone.now()

            if profile.plan == "free":
                return JsonResponse({
                    "success": False,
                    "message": "You do not have an active paid subscription."
                }, status=400)

            if (
                profile.subscription_expires_at
                and profile.subscription_expires_at <= now
            ):
                profile.plan = "free"
                profile.subscription_status = "expired"
                profile.save(update_fields=[
                    "plan",
                    "subscription_status",
                ])

                return JsonResponse({
                    "success": False,
                    "message": "Your subscription has already expired."
                }, status=400)

            if profile.cancel_at_period_end:
                return JsonResponse({
                    "success": True,
                    "message": "Your subscription is already scheduled for cancellation.",
                    "expiresAt": (
                        profile.subscription_expires_at.isoformat()
                        if profile.subscription_expires_at else None
                    ),
                })

            subscription_code = profile.paystack_subscription_code
            email_token = profile.paystack_email_token

            if not subscription_code or not email_token:
                return JsonResponse({
                    "success": False,
                    "message": "Your Paystack subscription details are incomplete. Please contact support."
                }, status=400)

            headers = paystack_headers()

            response = requests.post(
                f"{settings.PAYSTACK_BASE_URL}/subscription/disable",
                headers=headers,
                json={
                    "code": subscription_code,
                    "token": email_token,
                },
                timeout=30,
            )

            try:
                result = response.json()
            except ValueError:
                result = {}

            if (
                not response.ok
                or not isinstance(result, dict)
                or result.get("status") is not True
            ):
                return JsonResponse({
                    "success": False,
                    "message": (
                        result.get("message")
                        or "Paystack could not cancel your subscription. Please try again."
                    ),
                }, status=502)

            profile.cancel_at_period_end = True
            profile.subscription_cancelled_at = now
            profile.subscription_status = "cancelled"

            profile.save(update_fields=[
                "cancel_at_period_end",
                "subscription_cancelled_at",
                "subscription_status",
            ])

            return JsonResponse({
                "success": True,
                "message": "Recurring billing has been cancelled. Your paid access will continue until your subscription expires.",
                "expiresAt": (
                    profile.subscription_expires_at.isoformat()
                    if profile.subscription_expires_at else None
                ),
            })

    except Profile.DoesNotExist:
        return JsonResponse({
            "success": False,
            "message": "Account profile not found."
        }, status=404)

    except requests.RequestException:
        return JsonResponse({
            "success": False,
            "message": "Could not connect to Paystack. Please try again."
        }, status=503)

    except ValueError as error:
        return JsonResponse({
            "success": False,
            "message": str(error)
        }, status=503)

# ==========================================
# SUBSCRIPTION CANCELLATION
# ==========================================

def handle_subscription_cancellation(data):

    if not isinstance(data, dict):
        raise ValueError("Invalid subscription data.")

    with transaction.atomic():

        profile = find_profile_from_subscription(data)

        if not profile:
            raise ValueError(
                "Cancellation subscription was not recognised."
            )

        now = timezone.now()

        profile.cancel_at_period_end = True

        if not profile.subscription_cancelled_at:
            profile.subscription_cancelled_at = now

        if (
            profile.subscription_expires_at
            and profile.subscription_expires_at <= now
        ):
            profile.plan = "free"
            profile.subscription_status = "expired"
        else:
            profile.subscription_status = "cancelled"

        profile.save(update_fields=[
            "cancel_at_period_end",
            "subscription_cancelled_at",
            "plan",
            "subscription_status",
        ])


# ==========================================
# SUBSCRIPTION DISABLED
# ==========================================

def handle_subscription_disabled(data):

    if not isinstance(data, dict):
        raise ValueError("Invalid disabled subscription data.")

    with transaction.atomic():

        profile = find_profile_from_subscription(data)

        if not profile:
            raise ValueError(
                "Disabled subscription was not recognised."
            )

        now = timezone.now()

        profile.cancel_at_period_end = True

        if not profile.subscription_cancelled_at:
            profile.subscription_cancelled_at = now

        # Disabling recurring billing must not remove
        # access that the customer has already paid for.

        if (
            profile.subscription_expires_at
            and profile.subscription_expires_at > now
        ):
            profile.subscription_status = "cancelled"
        else:
            profile.plan = "free"
            profile.subscription_status = "expired"

        profile.save(update_fields=[
            "cancel_at_period_end",
            "subscription_cancelled_at",
            "plan",
            "subscription_status",
        ])

# # ==========================================
# # SUBSCRIPTION CANCELLATION
# # ==========================================

# def handle_subscription_cancellation(data):

#     if not isinstance(data, dict):
#         raise ValueError("Invalid subscription data.")

#     profile = find_profile_from_subscription(data)

#     if not profile:
#         raise ValueError(
#             "Cancellation subscription was not recognised."
#         )

#     with transaction.atomic():

#         profile = Profile.objects.select_for_update().get(
#             id=profile.id
#         )

#         profile.cancel_at_period_end = True

#         if not profile.subscription_cancelled_at:
#             profile.subscription_cancelled_at = timezone.now()

#         if (
#             profile.subscription_expires_at
#             and profile.subscription_expires_at <= timezone.now()
#         ):
#             profile.plan = "free"
#             profile.subscription_status = "expired"

#         else:
#             profile.subscription_status = "cancelled"

#         profile.save(update_fields=[
#             "cancel_at_period_end",
#             "subscription_cancelled_at",
#             "plan",
#             "subscription_status",
#         ])


# ==========================================
# PAYSTACK WEBHOOK
# ==========================================

@csrf_exempt
@require_POST
def paystack_webhook(request):

    if not verify_paystack_webhook_signature(request):

        return JsonResponse({
            "success": False,
            "message": "Invalid webhook signature."
        }, status=401)

    try:

        payload = json.loads(request.body)

    except (ValueError, UnicodeDecodeError):

        return JsonResponse({
            "success": False,
            "message": "Invalid webhook payload."
        }, status=400)

    if not isinstance(payload, dict):

        return JsonResponse({
            "success": False,
            "message": "Invalid webhook event."
        }, status=400)

    event_type = payload.get("event", "")
    event_data = payload.get("data", {})

    if (
        not isinstance(event_type, str)
        or not isinstance(event_data, dict)
    ):

        return JsonResponse({
            "success": False,
            "message": "Invalid webhook structure."
        }, status=400)

    if event_type == "ping":

        return JsonResponse({
            "success": True,
            "message": "Webhook connection successful."
        })

    event_key = hashlib.sha256(
        request.body
    ).hexdigest()

    try:

        with transaction.atomic():

            webhook_event, created = (
                PaystackWebhookEvent.objects.get_or_create(
                    event_key=event_key,
                    defaults={
                        "event_type": event_type,
                    }
                )
            )

            if not created:

                if webhook_event.processed:

                    return JsonResponse({
                        "success": True,
                        "message": "Event already processed."
                    })

                return JsonResponse({
                    "success": False,
                    "message": "Event is already being processed."
                }, status=503)

            # Initial payment or renewal.

            if event_type == "charge.success":

                handle_successful_charge(event_data)

            # New subscription created.

            elif event_type == "subscription.create":

                handle_subscription_created(event_data)

            # Invoice payment failed.

            elif event_type == "invoice.payment_failed":

                handle_failed_invoice(event_data)

            # Cancellation requested.

            elif event_type == "subscription.not_renew":

                handle_subscription_cancellation(event_data)

            # Subscription disabled.

            elif event_type == "subscription.disable":

                handle_subscription_disabled(event_data)

            # Other recognised Paystack events are acknowledged
            # without modifying subscription access.

            webhook_event.processed = True
            webhook_event.processed_at = timezone.now()

            webhook_event.save(update_fields=[
                "processed",
                "processed_at",
            ])

        return JsonResponse({
            "success": True,
            "message": "Webhook processed successfully."
        })

    except Exception as error:

        print("PAYSTACK WEBHOOK ERROR:", error)

        return JsonResponse({
            "success": False,
            "message": "Webhook processing failed."
        }, status=500)