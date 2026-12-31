from datetime import timedelta

from django.db.models import Count, Sum, Avg, Q
from django.utils import timezone

from .usage_models import AIUsageRecord


# ==========================================
# BASE USAGE QUERY
# ==========================================

def get_usage_queryset(
    start_date=None,
    end_date=None,
    plan=None,
    companion_type=None,
    model=None,
    user_id=None,
):

    queryset = AIUsageRecord.objects.all()

    if start_date is not None:
        queryset = queryset.filter(
            created_at__gte=start_date
        )

    if end_date is not None:
        queryset = queryset.filter(
            created_at__lt=end_date
        )

    if plan is not None:
        queryset = queryset.filter(plan=plan)

    if companion_type is not None:
        queryset = queryset.filter(
            companion_type=companion_type
        )

    if model is not None:
        queryset = queryset.filter(model=model)

    if user_id is not None:
        queryset = queryset.filter(user_id=user_id)

    return queryset


# ==========================================
# ANALYTICS RESULT FORMATTING
# ==========================================

def format_usage_result(result):

    result = dict(result)

    field_mapping = {

        "sum_input_tokens": "total_input_tokens",

        "sum_cache_creation_tokens": "total_cache_creation_input_tokens",

        "sum_cache_read_tokens": "total_cache_read_input_tokens",

        "sum_output_tokens": "total_output_tokens",

        "sum_all_tokens": "total_tokens",

        "sum_cost_usd": "total_cost_usd",

        "sum_cost_ngn": "total_cost_ngn",

        "avg_all_tokens": "average_tokens",

        "avg_cost_usd": "average_cost_usd",
    }

    for source, destination in field_mapping.items():

        if source in result:

            result[destination] = result.pop(source)

    for field in (
        "total_input_tokens",
        "total_cache_creation_input_tokens",
        "total_cache_read_input_tokens",
        "total_output_tokens",
        "total_tokens",
        "average_tokens",
    ):

        if field in result and result[field] is None:

            result[field] = 0

    if "unpriced_requests" in result:

        result["usd_cost_complete"] = (
            result["unpriced_requests"] == 0
        )

    if "ngn_priced_requests" in result:

        result["ngn_cost_complete"] = (
            result["ngn_priced_requests"]
            == result["total_requests"]
        )

    # BUDDIES CACHE ANALYTICS

    ordinary_input = result.get(
        "total_input_tokens", 0
    ) or 0

    cache_creation = result.get(
        "total_cache_creation_input_tokens", 0
    ) or 0

    cache_read = result.get(
        "total_cache_read_input_tokens", 0
    ) or 0

    requests = result.get(
        "total_requests", 0
    ) or 0

    cache_hits = result.get(
        "cache_hit_requests", 0
    ) or 0

    total_input = (
        ordinary_input
        + cache_creation
        + cache_read
    )

    result["total_effective_input_tokens"] = total_input

    result["cache_hit_rate"] = (
        round(cache_hits / requests * 100, 2)
        if requests else 0
    )

    result["cached_input_percentage"] = (
        round(cache_read / total_input * 100, 2)
        if total_input else 0
    )

    return result


# ==========================================
# SHARED AGGREGATION EXPRESSIONS
# ==========================================

def get_usage_aggregations():
    """
    Use aggregation aliases that do not conflict
    with existing database model field names.
    """

    return {

        "total_requests": Count("id"),

        "sum_input_tokens": Sum("input_tokens"),

        "sum_cache_creation_tokens": Sum(
            "cache_creation_input_tokens"
        ),

        "sum_cache_read_tokens": Sum(
            "cache_read_input_tokens"
        ),

        "cache_hit_requests": Count(
            "id",
            filter=Q(cache_read_input_tokens__gt=0),
        ),

        "cache_write_requests": Count(
            "id",
            filter=Q(cache_creation_input_tokens__gt=0),
        ),

        "sum_output_tokens": Sum("output_tokens"),

        "sum_all_tokens": Sum("total_tokens"),

        "sum_cost_usd": Sum("total_cost_usd"),

        "sum_cost_ngn": Sum("total_cost_ngn"),

        "avg_all_tokens": Avg("total_tokens"),

        "avg_cost_usd": Avg("total_cost_usd"),

        "priced_requests": Count(
            "id",
            filter=Q(
                total_cost_usd__isnull=False
            ),
        ),

        "unpriced_requests": Count(
            "id",
            filter=Q(
                total_cost_usd__isnull=True
            ),
        ),

        "ngn_priced_requests": Count(
            "id",
            filter=Q(
                total_cost_ngn__isnull=False
            ),
        ),

        "unique_users": Count(
            "user",
            distinct=True,
        ),
    }


# ==========================================
# GENERAL USAGE SUMMARY
# ==========================================

def get_usage_summary(queryset=None):

    if queryset is None:
        queryset = AIUsageRecord.objects.all()

    summary = queryset.aggregate(
        **get_usage_aggregations()
    )

    return format_usage_result(summary)


# ==========================================
# GROUPED USAGE ANALYTICS
# ==========================================

def get_grouped_usage(
    field,
    queryset=None,
):

    allowed_fields = {

        "plan",

        "companion_type",

        "model",

        "provider",

        "user_id",
    }

    if field not in allowed_fields:

        raise ValueError(
            "Invalid analytics grouping field."
        )

    if queryset is None:
        queryset = AIUsageRecord.objects.all()

    results = (

        queryset

        .order_by()

        .values(field)

        .annotate(
            **get_usage_aggregations()
        )

        .order_by(
            "-total_requests",
            field,
        )
    )

    return [
        format_usage_result(result)
        for result in results
    ]


# ==========================================
# SUBSCRIPTION PLAN ANALYTICS
# ==========================================

def get_plan_usage(queryset=None):

    return get_grouped_usage(
        "plan",
        queryset,
    )


# ==========================================
# COMPANION ANALYTICS
# ==========================================

def get_companion_usage(queryset=None):

    return get_grouped_usage(
        "companion_type",
        queryset,
    )


# ==========================================
# AI MODEL ANALYTICS
# ==========================================

def get_model_usage(queryset=None):

    return get_grouped_usage(
        "model",
        queryset,
    )


# ==========================================
# USER ANALYTICS
# ==========================================

def get_user_usage(queryset=None):

    return get_grouped_usage(
        "user_id",
        queryset,
    )


# ==========================================
# PROVIDER ANALYTICS
# ==========================================

def get_provider_usage(queryset=None):

    return get_grouped_usage(
        "provider",
        queryset,
    )


# ==========================================
# TODAY'S USAGE
# ==========================================

def get_today_usage():

    now = timezone.localtime()

    start = now.replace(

        hour=0,

        minute=0,

        second=0,

        microsecond=0,
    )

    queryset = get_usage_queryset(

        start_date=start,

        end_date=now,
    )

    return get_usage_summary(queryset)


# ==========================================
# LAST SEVEN DAYS
# ==========================================

def get_weekly_usage():

    now = timezone.now()

    start = now - timedelta(days=7)

    queryset = get_usage_queryset(

        start_date=start,

        end_date=now,
    )

    return get_usage_summary(queryset)


# ==========================================
# CURRENT MONTH USAGE
# ==========================================

def get_monthly_usage():

    now = timezone.localtime()

    start = now.replace(

        day=1,

        hour=0,

        minute=0,

        second=0,

        microsecond=0,
    )

    queryset = get_usage_queryset(

        start_date=start,

        end_date=now,
    )

    return get_usage_summary(queryset)


# ==========================================
# COMPLETE ANALYTICS REPORT
# ==========================================

def get_analytics_report():

    return {

        "today": get_today_usage(),

        "last_seven_days": get_weekly_usage(),

        "current_month": get_monthly_usage(),

        "all_time": get_usage_summary(),

        "by_plan": get_plan_usage(),

        "by_companion": get_companion_usage(),

        "by_model": get_model_usage(),

        "by_provider": get_provider_usage(),
    }