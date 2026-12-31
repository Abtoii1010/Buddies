import logging

from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.db import transaction

from .usage_models import AIUsageRecord


logger = logging.getLogger("buddies.ai_usage")


# ==========================================
# CONFIGURATION
# ==========================================

TOKENS_PER_MILLION = Decimal("1000000")

ZERO_COST = Decimal("0.00000000")

VALID_PLANS = {
    "free",
    "standard",
    "premium",
}


# ==========================================
# DECIMAL CONVERSION
# ==========================================

def to_decimal(value):

    try:
        result = Decimal(str(value))

        if not result.is_finite():
            return Decimal("0")

        return max(Decimal("0"), result)

    except (
        InvalidOperation,
        TypeError,
        ValueError,
    ):
        return Decimal("0")


# ==========================================
# TOKEN NORMALIZATION
# ==========================================

def normalize_token_count(value):

    try:
        return max(0, int(value))

    except (
        TypeError,
        ValueError,
        OverflowError,
    ):
        return 0


# ==========================================
# PLAN NORMALIZATION
# ==========================================

def normalize_cost_plan(plan):

    if not isinstance(plan, str):
        return "free"

    plan = plan.strip().lower()

    if plan not in VALID_PLANS:
        return "free"

    return plan


# ==========================================
# MODEL PRICING
# ==========================================

def get_model_pricing(model):

    pricing = getattr(
        settings,
        "ANTHROPIC_MODEL_PRICING",
        {},
    )

    if not isinstance(pricing, dict):
        return None

    model_pricing = pricing.get(model)

    if not isinstance(model_pricing, dict):
        return None

    try:

        input_price = Decimal(
            str(model_pricing["input"])
        )

        output_price = Decimal(
            str(model_pricing["output"])
        )

        if (
            not input_price.is_finite()
            or not output_price.is_finite()
            or input_price <= 0
            or output_price <= 0
        ):
            return None

    except (
        KeyError,
        InvalidOperation,
        TypeError,
        ValueError,
    ):
        return None

    result = {
        "input": input_price,
        "output": output_price,
    }

    for key in ("cache_creation", "cache_read"):

        try:
            price = Decimal(str(model_pricing[key]))

            if price.is_finite() and price > 0:
                result[key] = price

        except (
            KeyError,
            InvalidOperation,
            TypeError,
            ValueError,
        ):
            pass

    return result


# ==========================================
# TOKEN COST CALCULATION
# ==========================================

def calculate_token_cost(
    tokens,
    price_per_million,
):

    tokens = normalize_token_count(tokens)

    price = to_decimal(price_per_million)

    return (
        Decimal(tokens)
        / TOKENS_PER_MILLION
        * price
    )


# ==========================================
# AI REQUEST COST
# ==========================================

# BUDDIES CACHE-AWARE COST TRACKING

def calculate_ai_cost(
    model,
    input_tokens,
    output_tokens,
    cache_creation_input_tokens=0,
    cache_read_input_tokens=0,
):

    input_tokens = normalize_token_count(
        input_tokens
    )

    output_tokens = normalize_token_count(
        output_tokens
    )

    cache_creation_input_tokens = normalize_token_count(
        cache_creation_input_tokens
    )

    cache_read_input_tokens = normalize_token_count(
        cache_read_input_tokens
    )

    total_tokens = (
        input_tokens
        + output_tokens
        + cache_creation_input_tokens
        + cache_read_input_tokens
    )

    pricing = get_model_pricing(model)

    missing_cache_pricing = (
        pricing is not None
        and (
            (
                cache_creation_input_tokens > 0
                and "cache_creation" not in pricing
            )
            or (
                cache_read_input_tokens > 0
                and "cache_read" not in pricing
            )
        )
    )

    if pricing is None or missing_cache_pricing:

        return {
            "model": model,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": total_tokens,
            "cache_creation_input_tokens": cache_creation_input_tokens,
            "cache_read_input_tokens": cache_read_input_tokens,
            "input_cost_usd": None,
            "output_cost_usd": None,
            "total_cost_usd": None,
            "pricing_available": False,
        }

    input_cost = calculate_token_cost(
        input_tokens,
        pricing["input"],
    )

    input_cost += calculate_token_cost(
        cache_creation_input_tokens,
        pricing.get("cache_creation", 0),
    )

    input_cost += calculate_token_cost(
        cache_read_input_tokens,
        pricing.get("cache_read", 0),
    )

    output_cost = calculate_token_cost(
        output_tokens,
        pricing["output"],
    )

    return {
        "model": model,

        "input_tokens": input_tokens,

        "output_tokens": output_tokens,

        "total_tokens": total_tokens,

        "cache_creation_input_tokens": cache_creation_input_tokens,

        "cache_read_input_tokens": cache_read_input_tokens,

        "input_cost_usd": input_cost.quantize(
            ZERO_COST
        ),

        "output_cost_usd": output_cost.quantize(
            ZERO_COST
        ),

        "total_cost_usd": (
            input_cost + output_cost
        ).quantize(ZERO_COST),

        "pricing_available": True,
    }


# ==========================================
# CURRENCY CONVERSION
# ==========================================

def convert_usd_to_ngn(
    amount_usd,
    exchange_rate=None,
):

    if amount_usd is None:
        return None

    if exchange_rate is None:

        exchange_rate = getattr(
            settings,
            "AI_COST_USD_TO_NGN",
            None,
        )

    rate = to_decimal(exchange_rate)

    if rate <= 0:
        return None

    amount = to_decimal(amount_usd)

    return (
        amount * rate
    ).quantize(Decimal("0.01"))


# ==========================================
# BUILD USAGE RECORD
# ==========================================

def build_usage_record(
    user_id,
    plan,
    companion_type,
    model,
    input_tokens,
    output_tokens,
    conversation_id=None,
    provider_response_id=None,
    cache_creation_input_tokens=0,
    cache_read_input_tokens=0,
):

    cost = calculate_ai_cost(
        model=model,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cache_creation_input_tokens=cache_creation_input_tokens,
        cache_read_input_tokens=cache_read_input_tokens,
    )

    return {

        "user_id": user_id,

        "conversation_id": conversation_id,

        "plan": normalize_cost_plan(plan),

        "companion_type": companion_type,

        "provider": "anthropic",

        "model": model,

        "provider_response_id": (
            provider_response_id or None
        ),

        "input_tokens": cost["input_tokens"],

        "output_tokens": cost["output_tokens"],

        "total_tokens": cost["total_tokens"],

        "cache_creation_input_tokens": cost["cache_creation_input_tokens"],

        "cache_read_input_tokens": cost["cache_read_input_tokens"],

        "input_cost_usd": cost["input_cost_usd"],

        "output_cost_usd": cost["output_cost_usd"],

        "total_cost_usd": cost["total_cost_usd"],

        "total_cost_ngn": convert_usd_to_ngn(
            cost["total_cost_usd"]
        ),

        "pricing_available": cost["pricing_available"],
    }


# ==========================================
# PERSIST USAGE RECORD
# ==========================================

def save_usage_record(record):
    """
    Store usage information without storing
    conversation text, images or API keys.

    Provider response IDs prevent duplicate
    records when available.
    """

    data = {

        "user_id": record["user_id"],

        "conversation_id": record["conversation_id"],

        "plan": record["plan"],

        "companion_type": record["companion_type"],

        "provider": record["provider"],

        "model": record["model"],

        "input_tokens": record["input_tokens"],

        "output_tokens": record["output_tokens"],

        "total_tokens": record["total_tokens"],

        "cache_creation_input_tokens": record.get(
            "cache_creation_input_tokens", 0
        ),

        "cache_read_input_tokens": record.get(
            "cache_read_input_tokens", 0
        ),

        "input_cost_usd": record["input_cost_usd"],

        "output_cost_usd": record["output_cost_usd"],

        "total_cost_usd": record["total_cost_usd"],

        "total_cost_ngn": record["total_cost_ngn"],

        "pricing_available": record["pricing_available"],
    }

    response_id = record.get(
        "provider_response_id"
    )

    with transaction.atomic():

        if response_id:

            usage_record, created = (
                AIUsageRecord.objects.get_or_create(
                    provider_response_id=response_id,
                    defaults=data,
                )
            )

            return usage_record, created

        usage_record = AIUsageRecord.objects.create(
            **data
        )

        return usage_record, True


# ==========================================
# LOG AI USAGE
# ==========================================

def log_usage_record(record):

    logger.info(

        (
            "AI_USAGE | "
            "user=%s | "
            "conversation=%s | "
            "plan=%s | "
            "companion=%s | "
            "model=%s | "
            "input_tokens=%s | "
            "output_tokens=%s | "
            "total_tokens=%s | "
            "cost_usd=%s | "
            "cost_ngn=%s | "
            "pricing_available=%s | "
            "database_saved=%s"
        ),

        record["user_id"],

        record["conversation_id"],

        record["plan"],

        record["companion_type"],

        record["model"],

        record["input_tokens"],

        record["output_tokens"],

        record["total_tokens"],

        record["total_cost_usd"],

        record["total_cost_ngn"],

        record["pricing_available"],

        record.get("database_saved", False),
    )


# ==========================================
# AUTOMATIC AI USAGE TRACKING
# ==========================================

def track_ai_usage(
    user_id,
    plan,
    companion_type,
    model,
    input_tokens,
    output_tokens,
    conversation_id=None,
    provider_response_id=None,
    cache_creation_input_tokens=0,
    cache_read_input_tokens=0,
):

    record = build_usage_record(

        user_id=user_id,

        plan=plan,

        companion_type=companion_type,

        model=model,

        input_tokens=input_tokens,

        output_tokens=output_tokens,

        conversation_id=conversation_id,

        provider_response_id=provider_response_id,
        cache_creation_input_tokens=cache_creation_input_tokens,
        cache_read_input_tokens=cache_read_input_tokens,
    )

    record["database_saved"] = False

    record["database_record_id"] = None

    record["duplicate"] = False

    # Database failure must not interrupt
    # an otherwise successful AI response.

    try:

        usage_record, created = save_usage_record(
            record
        )

        record["database_saved"] = True

        record["database_record_id"] = (
            usage_record.pk
        )

        record["duplicate"] = not created

    except Exception:

        logger.warning(
            "Buddies AI usage database save failed."
        )

    if not record["duplicate"]:

        log_usage_record(record)

    return record


# ==========================================
# MONTHLY COST ESTIMATION
# ==========================================

def estimate_monthly_cost(
    model,
    messages_per_day,
    average_input_tokens,
    average_output_tokens,
    days=30,
):

    messages_per_day = normalize_token_count(
        messages_per_day
    )

    days = normalize_token_count(days)

    monthly_messages = messages_per_day * days

    monthly_input_tokens = (
        monthly_messages
        * normalize_token_count(
            average_input_tokens
        )
    )

    monthly_output_tokens = (
        monthly_messages
        * normalize_token_count(
            average_output_tokens
        )
    )

    cost = calculate_ai_cost(

        model=model,

        input_tokens=monthly_input_tokens,

        output_tokens=monthly_output_tokens,
    )

    return {

        "model": model,

        "monthly_messages": monthly_messages,

        "monthly_input_tokens": monthly_input_tokens,

        "monthly_output_tokens": monthly_output_tokens,

        "monthly_total_tokens": cost["total_tokens"],

        "monthly_cost_usd": cost["total_cost_usd"],

        "monthly_cost_ngn": convert_usd_to_ngn(
            cost["total_cost_usd"]
        ),

        "pricing_available": cost["pricing_available"],
    }


# ==========================================
# SUBSCRIPTION CONTRIBUTION
# ==========================================

def calculate_subscription_margin(
    subscription_revenue,
    ai_cost,
    other_variable_costs=0,
):

    if ai_cost is None:
        return None

    revenue = to_decimal(
        subscription_revenue
    )

    ai_cost = to_decimal(ai_cost)

    other_costs = to_decimal(
        other_variable_costs
    )

    total_cost = ai_cost + other_costs

    contribution = revenue - total_cost

    margin_percentage = (
        contribution / revenue * 100
        if revenue > 0
        else None
    )

    return {

        "revenue": revenue,

        "ai_cost": ai_cost,

        "other_variable_costs": other_costs,

        "total_cost": total_cost,

        "contribution": contribution.quantize(
            Decimal("0.01")
        ),

        "margin_percentage": (
            margin_percentage.quantize(
                Decimal("0.01")
            )
            if margin_percentage is not None
            else None
        ),
    }