from copy import deepcopy
from decimal import Decimal

from django.conf import settings

from django.utils import timezone

from .companion_engine.plan_intelligence import (
    normalize_plan,
    get_plan_intelligence,
)

from .companion_engine.companion_registry import (
    is_valid_companion,
)


# ==========================================
# SUBSCRIPTION ENTITLEMENTS
# ==========================================

PLAN_LIMITS = {

    "free": {
        "name": "Free",
        "price": 0,
        "messages": 40,
        "companions": 1,
        "voice_minutes": 0,
        "replacements": 0,
    },

    "standard": {
        "name": "Standard",
        "price": float(settings.PLAN_DISPLAY_PRICES["standard"]),
        "messages": 100,
        "companions": 3,
        "voice_minutes": 20,
        "replacements": 2,
    },

    "premium": {
        "name": "Premium",
        "price": float(settings.PLAN_DISPLAY_PRICES["premium"]),
        "messages": 250,
        "companions": 10,
        "voice_minutes": 60,
        "replacements": None,
    },
}


# ==========================================
# EFFECTIVE SUBSCRIPTION PLAN
# ==========================================

def get_effective_plan(profile, now=None):

    if now is None:
        now = timezone.now()

    plan = normalize_plan(
        getattr(profile, "plan", "free")
    )

    if plan == "free":
        return "free"

    status = getattr(
        profile,
        "subscription_status",
        None,
    )

    expires_at = getattr(
        profile,
        "subscription_expires_at",
        None,
    )

    if status not in ("active", "cancelled"):
        return "free"

    if expires_at is None:
        return "free"

    if timezone.is_naive(expires_at):
        return "free"

    if expires_at <= now:
        return "free"

    return plan


# ==========================================
# PLAN ENTITLEMENTS
# ==========================================

def get_plan_entitlements(plan="free"):
    """
    Return centralized subscription entitlements.

    Display prices are resolved from Django settings.
    Payment amounts remain independently configured.
    """

    plan = normalize_plan(plan)

    entitlements = deepcopy(PLAN_LIMITS[plan])

    if plan == "free":

        entitlements["price"] = 0

    else:

        price = Decimal(
            str(settings.PLAN_DISPLAY_PRICES[plan])
        )

        if not price.is_finite() or price <= 0:

            raise ValueError(
                "Invalid subscription display price."
            )

        entitlements["price"] = float(price)

    return entitlements


def get_profile_entitlements(profile):

    return get_plan_entitlements(
        get_effective_plan(profile)
    )


# ==========================================
# SUBSCRIPTION VALIDATION
# ==========================================

def has_paid_subscription(profile):

    return get_effective_plan(profile) in (
        "standard",
        "premium",
    )


def has_standard_access(profile):

    return get_effective_plan(profile) in (
        "standard",
        "premium",
    )


def has_premium_access(profile):

    return get_effective_plan(profile) == "premium"


# ==========================================
# COMPANION SELECTION VALIDATION
# ==========================================

def get_selected_companions(profile):

    selected = getattr(
        profile,
        "selected_companions",
        [],
    )

    if not isinstance(selected, list):
        return []

    cleaned = []

    for companion in selected:

        if not isinstance(companion, str):
            continue

        if not is_valid_companion(companion):
            continue

        if companion not in cleaned:
            cleaned.append(companion)

    return cleaned


# ==========================================
# ACCESSIBLE COMPANIONS
# ==========================================

def get_accessible_companions(profile):
    """
    Return companions permitted by the effective plan.

    Access is determined by stable selection order,
    not by the currently active companion.
    """

    selected = get_selected_companions(profile)

    limit = get_profile_entitlements(
        profile
    )["companions"]

    return selected[:limit]


# ==========================================
# LOCKED COMPANIONS
# ==========================================

def stabilize_companion_selection(profile):
    """
    Preserve the active companion when it falls
    outside the current subscription allowance.

    Once stabilized, ordinary switching does not
    change the accessible companion group.

    The caller is responsible for saving the profile.
    """

    selected = get_selected_companions(profile)

    limit = get_profile_entitlements(
        profile
    )["companions"]

    active = getattr(
        profile,
        "active_companion",
        None,
    )

    if (
        active in selected
        and active not in selected[:limit]
        and limit > 0
    ):

        selected.remove(active)

        selected.insert(0, active)

    changed = (
        selected != profile.selected_companions
    )

    if changed:

        profile.selected_companions = selected

    return changed


def get_locked_companions(profile):


    selected = get_selected_companions(profile)

    accessible = set(
        get_accessible_companions(profile)
    )

    return [
        companion
        for companion in selected
        if companion not in accessible
    ]


# ==========================================
# COMPANION ACCESS VALIDATION
# ==========================================

def can_access_companion(profile, companion):

    return companion in get_accessible_companions(
        profile
    )


def can_add_companion(profile):

    if get_effective_plan(profile) == "free":

        return False

    entitlements = get_profile_entitlements(
        profile
    )

    selected = get_selected_companions(profile)

    return len(selected) < entitlements["companions"]


# ==========================================
# MESSAGE ENTITLEMENTS
# ==========================================

def get_message_entitlements(profile):

    limit = get_profile_entitlements(
        profile
    )["messages"]

    used = 0

    if getattr(profile, "usage_date", None) == timezone.localdate():

        used = max(
            0,
            getattr(profile, "messages_used", 0),
        )

    return {
        "dailyMessageLimit": limit,
        "messagesUsed": used,
        "messagesRemaining": max(0, limit - used),
        "canSendMessage": used < limit,
    }


# ==========================================
# VOICE ENTITLEMENTS
# ==========================================

def get_voice_entitlements(profile):

    limit = get_profile_entitlements(
        profile
    )["voice_minutes"]

    current_month = timezone.localdate().replace(
        day=1
    )

    used = 0

    if getattr(
        profile,
        "voice_usage_month",
        None,
    ) == current_month:

        used = max(
            0,
            getattr(profile, "voice_minutes_used", 0),
        )

    return {
        "monthlyVoiceLimit": limit,
        "voiceMinutesUsed": used,
        "voiceMinutesRemaining": max(0, limit - used),
        "voiceAllowanceAvailable": limit > used,
    }


# ==========================================
# REPLACEMENT ENTITLEMENTS
# ==========================================

def get_replacement_entitlements(profile):

    limit = get_profile_entitlements(
        profile
    )["replacements"]

    current_month = timezone.localdate().replace(
        day=1
    )

    used = 0

    if getattr(
        profile,
        "companion_replacement_month",
        None,
    ) == current_month:

        used = max(
            0,
            getattr(
                profile,
                "companion_replacements_used",
                0,
            ),
        )

    unlimited = limit is None

    remaining = (
        None
        if unlimited
        else max(0, limit - used)
    )

    return {
        "replacementLimit": limit,
        "replacementsUsed": used,
        "replacementsRemaining": remaining,
        "unlimitedReplacements": unlimited,
        "canReplaceCompanion": (
            unlimited or remaining > 0
        ),
    }


# ==========================================
# COMPANION INTELLIGENCE CAPABILITIES
# ==========================================

def get_intelligence_capabilities(plan="free"):

    plan = normalize_plan(plan)

    intelligence = get_plan_intelligence(plan)

    return {

        "intelligenceLevel": intelligence["level"],

        "intelligenceName": intelligence["intelligence"],

        "expertiseLevel": intelligence["expertise_level"],

        "historyLimit": intelligence["history_limit"],

        "memoryLimit": intelligence["memory_limit"],

        "maxResponseTokens": intelligence["max_tokens"],

        "reasoning": intelligence["reasoning"],

        "emotionalAwareness": intelligence[
            "emotional_awareness"
        ],

        "personalization": intelligence[
            "personalization"
        ],

        "contextAwareness": intelligence[
            "context_awareness"
        ],

        "planning": intelligence["planning"],
    }


# ==========================================
# COMPLETE PROFILE CAPABILITIES
# ==========================================

def get_subscription_capabilities(profile):

    plan = get_effective_plan(profile)

    entitlements = get_plan_entitlements(plan)

    selected = get_selected_companions(profile)

    accessible = get_accessible_companions(profile)

    locked = get_locked_companions(profile)

    return {

        "plan": plan,

        "planName": entitlements["name"],

        "isPaid": plan != "free",

        "companionLimit": entitlements["companions"],

        "selectedCompanions": selected,

        "accessibleCompanions": accessible,

        "lockedCompanions": locked,

        "companionSlotsRemaining": max(
            0,
            entitlements["companions"] - len(selected),
        ),

        "canAddCompanion": can_add_companion(profile),

        "canSwitchCompanion": len(accessible) > 1,

        **get_message_entitlements(profile),

        **get_voice_entitlements(profile),

        **get_replacement_entitlements(profile),

        "intelligence": get_intelligence_capabilities(
            plan
        ),
    }


# ==========================================
# PUBLIC PLAN COMPARISON
# ==========================================

def get_all_plan_capabilities():

    result = {}

    for plan in ("free", "standard", "premium"):

        entitlements = get_plan_entitlements(plan)

        result[plan] = {

            "plan": plan,

            "planName": entitlements["name"],

            "dailyMessageLimit": entitlements["messages"],

            "companionLimit": entitlements["companions"],

            "monthlyVoiceLimit": entitlements[
                "voice_minutes"
            ],

            "replacementLimit": entitlements[
                "replacements"
            ],

            "unlimitedReplacements": (
                entitlements["replacements"] is None
            ),

            "intelligence": get_intelligence_capabilities(
                plan
            ),
        }

    return result