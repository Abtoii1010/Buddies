from decimal import Decimal

from django.conf import settings

from .subscription_engine import (
    get_plan_entitlements,
    get_effective_plan,
    get_subscription_capabilities,
    get_intelligence_capabilities,
)


# ==========================================
# PAID SUBSCRIPTION CONFIGURATION
# ==========================================

PAID_PLANS = (
    "standard",
    "premium",
)


PLAN_CODE_SETTINGS = {
    "standard": "PAYSTACK_STANDARD_PLAN_CODE",
    "premium": "PAYSTACK_PREMIUM_PLAN_CODE",
}


# ==========================================
# PLAN CODE RESOLUTION
# ==========================================

def get_payment_plan_code(plan):

    setting_name = PLAN_CODE_SETTINGS.get(plan)

    if not setting_name:
        return None

    code = getattr(
        settings,
        setting_name,
        "",
    )

    if not isinstance(code, str):
        return None

    return code.strip() or None


def resolve_payment_plan(plan_code):

    if not isinstance(plan_code, str):
        return None

    plan_code = plan_code.strip()

    if not plan_code:
        return None

    matches = [
        plan
        for plan in PAID_PLANS
        if get_payment_plan_code(plan) == plan_code
    ]

    # Reject missing or ambiguous configurations.

    if len(matches) != 1:
        return None

    return matches[0]


# ==========================================
# DISPLAY PRICING
# ==========================================

def get_display_price(plan):

    if plan == "free":
        return Decimal("0.00")

    if plan not in PAID_PLANS:
        raise ValueError("Invalid subscription plan.")

    prices = settings.PLAN_DISPLAY_PRICES

    if plan not in prices:
        raise ValueError(
            "Subscription display price is missing."
        )

    price = Decimal(str(prices[plan]))

    if not price.is_finite() or price <= 0:
        raise ValueError(
            "Invalid subscription display price."
        )

    return price


# ==========================================
# TEST PAYMENT PRICING
# ==========================================

def get_test_payment_price(plan):

    if plan not in PAID_PLANS:
        raise ValueError("Invalid paid subscription plan.")

    prices = settings.PLAN_TEST_PRICES

    if plan not in prices:
        raise ValueError(
            "Subscription payment price is missing."
        )

    price = Decimal(str(prices[plan]))

    if not price.is_finite() or price <= 0:
        raise ValueError(
            "Invalid subscription payment price."
        )

    if price != price.quantize(Decimal("0.01")):
        raise ValueError(
            "Payment price contains invalid precision."
        )

    return price


# ==========================================
# PAYMENT PLAN CONFIGURATION
# ==========================================

def get_payment_plan_details(plan):

    if plan not in PAID_PLANS:
        raise ValueError("Invalid paid subscription plan.")

    entitlements = get_plan_entitlements(plan)

    return {

        "name": entitlements["name"],

        "messages": entitlements["messages"],

        "companions": entitlements["companions"],

        "voice_minutes": entitlements["voice_minutes"],

        "replacements": entitlements["replacements"],

        "plan_setting": PLAN_CODE_SETTINGS[plan],

        "display_price": get_display_price(plan),

        "test_price": get_test_payment_price(plan),

        "intelligence": get_intelligence_capabilities(
            plan
        ),
    }


def get_all_payment_plans():

    return {
        plan: get_payment_plan_details(plan)
        for plan in PAID_PLANS
    }


# ==========================================
# RENEWAL PLAN RESOLUTION
# ==========================================

def resolve_renewal_plan(profile):

    subscription_code = getattr(
        profile,
        "paystack_subscription_code",
        "",
    )

    if not subscription_code:
        return None

    plan_code = getattr(
        profile,
        "paystack_plan_code",
        "",
    )

    purchased_plan = resolve_payment_plan(
        plan_code
    )

    if purchased_plan not in PAID_PLANS:
        return None

    return purchased_plan


# ==========================================
# PAYMENT AMOUNT VERIFICATION
# ==========================================

def validate_payment_amount(expected_amount, received_amount):

    if type(received_amount) is not int:
        return False

    if received_amount <= 0:
        return False

    try:

        expected = Decimal(str(expected_amount))

        if not expected.is_finite() or expected <= 0:
            return False

        expected_minor_units = expected * 100

        if expected_minor_units != (
            expected_minor_units.to_integral_value()
        ):
            return False

        return (
            received_amount
            == int(expected_minor_units)
        )

    except (ArithmeticError, TypeError, ValueError):

        return False


# ==========================================
# PAYMENT CAPABILITIES
# ==========================================

def get_payment_capabilities(profile):

    return {

        "effectivePlan": get_effective_plan(profile),

        "capabilities": get_subscription_capabilities(
            profile
        ),
    }