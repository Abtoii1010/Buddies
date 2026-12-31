import json

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.views.decorators.http import require_POST, require_GET
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from django.contrib.auth.models import User
from django.contrib.auth import (
    login,
    authenticate,
    logout,
    update_session_auth_hash,
)
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_date

from .models import Profile, Conversation, Message, CompanionMemory
from .conversation_engine import generate_response
from .ai_engine import generate_ai_response

from .subscription_engine import (
    PLAN_LIMITS,
    get_effective_plan,
    get_profile_entitlements,
    get_accessible_companions,
    get_locked_companions,
    can_access_companion,
    get_subscription_capabilities,
    get_all_plan_capabilities,
    stabilize_companion_selection,
)

from .image_service import (
    validate_image,
    upload_chat_image,
    get_secure_image_url,
    delete_chat_image,
)


# =====================================================
# COMPANION CONFIGURATION
# =====================================================

AVAILABLE_COMPANIONS = [
    "Male Friend",
    "Female Friend",
    "Mother Figure",
    "Father Figure",
    "Guardian",
    "Grandparent",
    "Financial Coach",
    "Motivator",
    "AI Assistant",
    "Custom AI",
]

PERSONALITY_OPTIONS = [
    "Friendly",
    "Calm",
    "Funny",
    "Motivational",
    "Thoughtful",
    "Professional",
]

COMMUNICATION_OPTIONS = [
    "Casual and natural",
    "Short and straightforward",
    "Detailed explanations",
    "Friendly and expressive",
    "Calm and gentle",
]


# =====================================================
# PLAN LIMITS
# =====================================================

# PLAN_LIMITS is imported from subscription_engine.


# =====================================================
# COMPANION SETTINGS HELPERS
# =====================================================

def default_companion_settings(companion):
    return {
        "name": companion,
        "personality": ["Friendly"],
        "communicationStyle": "Casual and natural",
        "customInstructions": "",
    }


def get_companion_settings(profile, companion):
    settings_data = profile.companion_settings or {}
    result = settings_data.get(companion)

    if not isinstance(result, dict):
        return default_companion_settings(companion)

    return {
        **default_companion_settings(companion),
        **result,
    }


def sync_legacy_companion_fields(profile):
    active = profile.active_companion

    if not active:
        return

    settings_data = get_companion_settings(profile, active)

    profile.companion_name = settings_data.get("name", active)
    profile.companion_personality = settings_data.get(
        "personality", ["Friendly"]
    )
    profile.communication_style = settings_data.get(
        "communicationStyle", "Casual and natural"
    )
    profile.custom_instructions = settings_data.get(
        "customInstructions", ""
    )


def initialize_companions(profile):
    changed = False

    if not isinstance(profile.selected_companions, list):
        profile.selected_companions = []
        changed = True

    if not isinstance(profile.companion_settings, dict):
        profile.companion_settings = {}
        changed = True

    cleaned = []

    for companion in profile.selected_companions:
        if (
            isinstance(companion, str)
            and companion in AVAILABLE_COMPANIONS
            and companion not in cleaned
        ):
            cleaned.append(companion)

    if cleaned != profile.selected_companions:
        profile.selected_companions = cleaned
        changed = True

    for companion in profile.selected_companions:
        if companion not in profile.companion_settings:
            profile.companion_settings[companion] = (
                default_companion_settings(companion)
            )
            changed = True

    if profile.active_companion not in profile.selected_companions:
        profile.active_companion = (
            profile.selected_companions[0]
            if profile.selected_companions else ""
        )
        changed = True

    if stabilize_companion_selection(profile):
        changed = True

    accessible = get_accessible_companions(profile)

    if profile.active_companion not in accessible:

        new_active = accessible[0] if accessible else ""

        if profile.active_companion != new_active:

            profile.active_companion = new_active

            changed = True

    sync_legacy_companion_fields(profile)

    if changed:
        profile.save()

    return profile


# =====================================================
# PLAN HELPERS
# =====================================================

def get_plan_details(profile):

    return get_profile_entitlements(profile)


def refresh_subscription(profile):

    effective_plan = get_effective_plan(profile)

    if profile.plan != effective_plan:

        profile.plan = effective_plan
        profile.subscription_status = "expired"

        profile.save(update_fields=[
            "plan",
            "subscription_status",
        ])

    elif (
        effective_plan == "free"
        and profile.subscription_status not in (
            "free",
            "expired",
        )
    ):

        profile.subscription_status = "free"

        profile.save(update_fields=[
            "subscription_status",
        ])

    return profile


# =====================================================
# DAILY MESSAGE USAGE RESET
# =====================================================

def reset_daily_usage(profile):
    today = timezone.localdate()

    if profile.usage_date != today:
        profile.messages_used = 0
        profile.usage_date = today
        profile.save(update_fields=[
            "messages_used",
            "usage_date",
        ])

    return profile


# =====================================================
# MONTHLY VOICE USAGE RESET
# =====================================================

def reset_monthly_voice_usage(profile):
    today = timezone.localdate()
    current_month = today.replace(day=1)

    if profile.voice_usage_month != current_month:
        profile.voice_minutes_used = 0
        profile.voice_usage_month = current_month
        profile.save(update_fields=[
            "voice_minutes_used",
            "voice_usage_month",
        ])

    return profile


# =====================================================
# MONTHLY COMPANION REPLACEMENT RESET
# =====================================================

def reset_companion_replacements(profile):
    today = timezone.localdate()
    current_month = today.replace(day=1)

    if profile.companion_replacement_month != current_month:
        profile.companion_replacements_used = 0
        profile.companion_replacement_month = current_month
        profile.save(update_fields=[
            "companion_replacements_used",
            "companion_replacement_month",
        ])

    return profile


def get_replacement_details(profile):
    reset_companion_replacements(profile)
    plan = get_plan_details(profile)
    limit = plan["replacements"]

    if limit is None:
        return {
            "replacementLimit": None,
            "replacementsUsed": profile.companion_replacements_used,
            "replacementsRemaining": None,
            "unlimitedReplacements": True,
        }

    remaining = max(
        0,
        limit - profile.companion_replacements_used
    )

    return {
        "replacementLimit": limit,
        "replacementsUsed": profile.companion_replacements_used,
        "replacementsRemaining": remaining,
        "unlimitedReplacements": False,
    }


def can_replace_companion(profile):
    details = get_replacement_details(profile)

    if details["unlimitedReplacements"]:
        return True

    return details["replacementsRemaining"] > 0


def consume_replacement(profile):
    reset_companion_replacements(profile)
    plan = get_plan_details(profile)

    if plan["replacements"] is None:
        return True

    if profile.companion_replacements_used >= plan["replacements"]:
        return False

    profile.companion_replacements_used += 1
    profile.save(update_fields=[
        "companion_replacements_used",
        "companion_replacement_month",
    ])

    return True


# =====================================================
# REFRESH PROFILE
# =====================================================

def refresh_profile(profile):
    refresh_subscription(profile)
    reset_daily_usage(profile)
    reset_monthly_voice_usage(profile)
    reset_companion_replacements(profile)
    return profile


# =====================================================
# COMPANION RESPONSE
# =====================================================

def companion_response(profile, message="Success"):

    plan = get_plan_details(profile)

    replacement_details = get_replacement_details(profile)

    return JsonResponse({

        "success": True,

        "message": message,

        "activeCompanion": profile.active_companion,

        "selectedCompanions": profile.selected_companions,

        "accessibleCompanions": get_accessible_companions(
            profile
        ),

        "lockedCompanions": get_locked_companions(
            profile
        ),

        "companionSettings": profile.companion_settings,

        "companionLimit": plan["companions"],

        "capabilities": get_subscription_capabilities(
            profile
        ),

        **replacement_details,
    })


# =====================================================
# REQUEST JSON
# =====================================================

def load_json(request):
    try:
        data = json.loads(request.body)

        if not isinstance(data, dict):
            return None

        return data

    except (json.JSONDecodeError, UnicodeDecodeError, TypeError):
        return None


# =====================================================
# CSRF TOKEN
# =====================================================

@ensure_csrf_cookie
def csrf_token(request):
    token = get_token(request)

    return JsonResponse({
        "success": True,
        "csrfToken": token,
    })


# =====================================================
# REGISTER
# =====================================================

@require_POST
@csrf_protect
def register(request):
    data = load_json(request)

    if data is None:
        return JsonResponse({
            "success": False,
            "message": "Invalid request data.",
        }, status=400)

    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return JsonResponse({
            "success": False,
            "message": "Please enter your email and password.",
        }, status=400)

    if User.objects.filter(email=email).exists():
        return JsonResponse({
            "success": False,
            "message": "An account with this email already exists.",
        }, status=409)

    try:
        validate_password(password)
    except ValidationError as error:
        return JsonResponse({
            "success": False,
            "message": error.messages[0],
        }, status=400)

    try:
        with transaction.atomic():
            user = User.objects.create_user(
                username=email,
                email=email,
                password=password,
            )
            Profile.objects.create(user=user)

        login(request, user)

        return JsonResponse({
            "success": True,
            "message": "Your Buddies account has been created!",
        }, status=201)

    except IntegrityError:
        return JsonResponse({
            "success": False,
            "message": "This account could not be created.",
        }, status=400)


# =====================================================
# LOGIN
# =====================================================

@require_POST
@csrf_protect
def user_login(request):
    data = load_json(request)

    if data is None:
        return JsonResponse({
            "success": False,
            "message": "Invalid request data.",
        }, status=400)

    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    user = authenticate(
        request,
        username=email,
        password=password,
    )

    if user is None:
        return JsonResponse({
            "success": False,
            "message": "Invalid email or password.",
        }, status=401)

    login(request, user)

    return JsonResponse({
        "success": True,
        "message": "Login successful!",
    })


# =====================================================
# SAVE PROFILE
# =====================================================

@require_POST
@csrf_protect
def save_profile(request):
    if not request.user.is_authenticated:
        return JsonResponse({
            "success": False,
            "message": "Please log in first.",
        }, status=401)

    data = load_json(request)

    if data is None:
        return JsonResponse({
            "success": False,
            "message": "Invalid request data.",
        }, status=400)

    try:
        with transaction.atomic():
            profile = Profile.objects.select_for_update().get(
                user=request.user
            )

            refresh_profile(profile)
            initialize_companions(profile)

            if "selectedCompanions" in data:
                selected = data["selectedCompanions"]

                if not isinstance(selected, list):
                    return JsonResponse({
                        "success": False,
                        "message": "Invalid companion selection.",
                    }, status=400)

                if not all(
                    isinstance(item, str)
                    and item in AVAILABLE_COMPANIONS
                    for item in selected
                ):
                    return JsonResponse({
                        "success": False,
                        "message": "Invalid companion selection.",
                    }, status=400)

                if len(selected) != len(set(selected)):
                    return JsonResponse({
                        "success": False,
                        "message": "Duplicate companion selections are not allowed.",
                    }, status=400)

                plan = get_plan_details(profile)

                if (
                    not profile.selected_companions
                    and len(selected) > plan["companions"]
                ):
                    return JsonResponse({
                        "success": False,
                        "message": (
                            f"Your {plan['name']} plan allows only "
                            f"{plan['companions']} companion(s)."
                        ),
                    }, status=403)

                if profile.selected_companions:
                    if set(selected) != set(profile.selected_companions):
                        return JsonResponse({
                            "success": False,
                            "message": (
                                "Use the companion management features "
                                "to change your companions."
                            ),
                        }, status=403)
                else:
                    profile.selected_companions = selected

                    for companion in selected:
                        profile.companion_settings[companion] = (
                            default_companion_settings(companion)
                        )

                    if selected:
                        profile.active_companion = selected[0]

            first_name = data.get("firstName")
            last_name = data.get("lastName")

            if first_name is not None:
                if not isinstance(first_name, str):
                    return JsonResponse({
                        "success": False,
                        "message": "Invalid first name.",
                    }, status=400)

                request.user.first_name = first_name.strip()

            if last_name is not None:
                if not isinstance(last_name, str):
                    return JsonResponse({
                        "success": False,
                        "message": "Invalid last name.",
                    }, status=400)

                request.user.last_name = last_name.strip()

            request.user.save(update_fields=[
                "first_name",
                "last_name",
            ])

            date_of_birth = data.get("dateOfBirth")

            if date_of_birth is not None:
                if date_of_birth:
                    if not isinstance(date_of_birth, str):
                        return JsonResponse({
                            "success": False,
                            "message": "Invalid date of birth.",
                        }, status=400)

                    parsed_date = parse_date(date_of_birth)

                    if parsed_date is None:
                        return JsonResponse({
                            "success": False,
                            "message": "Invalid date of birth.",
                        }, status=400)

                    profile.date_of_birth = parsed_date
                else:
                    profile.date_of_birth = None

            gender = data.get("gender")

            if gender is not None:
                if not isinstance(gender, str):
                    return JsonResponse({
                        "success": False,
                        "message": "Invalid gender information.",
                    }, status=400)

                profile.gender = gender

            if profile.selected_companions:
                active = profile.active_companion

                settings_data = get_companion_settings(
                    profile,
                    active
                )

                if "companionCustomName" in data:
                    name = data["companionCustomName"]

                    if not isinstance(name, str) or len(name) > 100:
                        return JsonResponse({
                            "success": False,
                            "message": "Invalid companion name.",
                        }, status=400)

                    settings_data["name"] = name.strip() or active

                if "companionPersonality" in data:
                    personality = data["companionPersonality"]

                    if (
                        not isinstance(personality, list)
                        or not all(
                            isinstance(item, str)
                            and item in PERSONALITY_OPTIONS
                            for item in personality
                        )
                    ):
                        return JsonResponse({
                            "success": False,
                            "message": "Invalid personality selection.",
                        }, status=400)

                    settings_data["personality"] = personality

                if "communicationStyle" in data:
                    style = data["communicationStyle"]

                    if (
                        not isinstance(style, str)
                        or style not in COMMUNICATION_OPTIONS
                    ):
                        return JsonResponse({
                            "success": False,
                            "message": "Invalid communication style.",
                        }, status=400)

                    settings_data["communicationStyle"] = style

                if "customInstructions" in data:
                    instructions = data["customInstructions"]

                    if (
                        not isinstance(instructions, str)
                        or len(instructions) > 500
                    ):
                        return JsonResponse({
                            "success": False,
                            "message": (
                                "Custom instructions must be "
                                "500 characters or fewer."
                            ),
                        }, status=400)

                    settings_data["customInstructions"] = instructions

                profile.companion_settings[active] = settings_data
                sync_legacy_companion_fields(profile)

            profile.save()

        return JsonResponse({
            "success": True,
            "message": "Your Buddies profile has been saved!",
        })

    except Profile.DoesNotExist:
        return JsonResponse({
            "success": False,
            "message": "Profile not found.",
        }, status=404)


# =====================================================
# GET LOGGED-IN USER
# =====================================================

@require_GET
def current_user(request):
    if not request.user.is_authenticated:
        return JsonResponse({
            "success": False,
            "message": "You are not logged in.",
        }, status=401)

    Profile.objects.get_or_create(user=request.user)

    with transaction.atomic():
        profile = Profile.objects.select_for_update().get(
            user=request.user
        )

        refresh_profile(profile)
        initialize_companions(profile)
        profile.save()

    plan_details = get_plan_details(profile)
    replacement_details = get_replacement_details(profile)

    daily_limit = plan_details["messages"]
    monthly_voice_limit = plan_details["voice_minutes"]

    return JsonResponse({
        "success": True,
        "user": {
            "id": request.user.id,
            "email": request.user.email,
            "firstName": request.user.first_name,
            "lastName": request.user.last_name,

            "dateOfBirth": (
                profile.date_of_birth.isoformat()
                if profile.date_of_birth else None
            ),

            "gender": profile.gender,
            "selectedCompanions": profile.selected_companions,
            "activeCompanion": profile.active_companion,
            "companionSettings": profile.companion_settings,
            "companionName": profile.companion_name,
            "companionPersonality": profile.companion_personality,
            "communicationStyle": profile.communication_style,
            "customInstructions": profile.custom_instructions,
            "availableCompanions": AVAILABLE_COMPANIONS,

            "accessibleCompanions": get_accessible_companions(
                profile
            ),

            "lockedCompanions": get_locked_companions(
                profile
            ),

            "capabilities": get_subscription_capabilities(
                profile
            ),

            "planCapabilities": get_all_plan_capabilities(),
            "plan": profile.plan,
            "planName": plan_details["name"],
            "planPrice": plan_details["price"],
            "subscriptionStatus": profile.subscription_status,

            "subscriptionExpiresAt": (
                profile.subscription_expires_at.isoformat()
                if profile.subscription_expires_at else None
            ),

            "messagesUsed": profile.messages_used,
            "dailyMessageLimit": daily_limit,

            "messagesRemaining": max(
                0,
                daily_limit - profile.messages_used
            ),

            "companionLimit": plan_details["companions"],
            **replacement_details,

            "voiceMinutesUsed": profile.voice_minutes_used,
            "monthlyVoiceLimit": monthly_voice_limit,

            "voiceMinutesRemaining": max(
                0,
                monthly_voice_limit - profile.voice_minutes_used
            ),
        }
    })


# =====================================================
# ADD COMPANION
# =====================================================

@require_POST
@csrf_protect
def add_companion(request):
    if not request.user.is_authenticated:
        return JsonResponse({
            "success": False,
            "message": "Please log in first.",
        }, status=401)

    data = load_json(request)

    if data is None:
        return JsonResponse({
            "success": False,
            "message": "Invalid request data.",
        }, status=400)

    companion = data.get("companion")

    if not isinstance(companion, str) or companion not in AVAILABLE_COMPANIONS:
        return JsonResponse({
            "success": False,
            "message": "Invalid companion.",
        }, status=400)

    with transaction.atomic():
        profile = Profile.objects.select_for_update().get(
            user=request.user
        )

        refresh_profile(profile)
        initialize_companions(profile)

        plan = get_plan_details(profile)

        if profile.plan == "free":
            return JsonResponse({
                "success": False,
                "upgradeRequired": True,
                "message": "Upgrade your plan to add more companions.",
            }, status=403)

        if companion in profile.selected_companions:
            return JsonResponse({
                "success": False,
                "message": "You already have this companion.",
            }, status=409)

        if len(profile.selected_companions) >= plan["companions"]:
            return JsonResponse({
                "success": False,
                "upgradeRequired": True,
                "message": "You have reached your companion limit.",
            }, status=403)

        profile.selected_companions.append(companion)

        profile.companion_settings[companion] = (
            default_companion_settings(companion)
        )

        if not profile.active_companion:
            profile.active_companion = companion

        sync_legacy_companion_fields(profile)
        profile.save()

    return companion_response(
        profile,
        "Companion added successfully!"
    )


# =====================================================
# SWITCH ACTIVE COMPANION
# =====================================================

@require_POST
@csrf_protect
def switch_companion(request):
    if not request.user.is_authenticated:
        return JsonResponse({
            "success": False,
            "message": "Please log in first.",
        }, status=401)

    data = load_json(request)

    if data is None:
        return JsonResponse({
            "success": False,
            "message": "Invalid request data.",
        }, status=400)

    companion = data.get("companion")

    if not isinstance(companion, str) or companion not in AVAILABLE_COMPANIONS:
        return JsonResponse({
            "success": False,
            "message": "Invalid companion.",
        }, status=400)

    with transaction.atomic():
        profile = Profile.objects.select_for_update().get(
            user=request.user
        )

        refresh_profile(profile)
        initialize_companions(profile)

        if companion not in profile.selected_companions:
            return JsonResponse({
                "success": False,
                "message": "You do not have this companion.",
            }, status=403)

        if not can_access_companion(profile, companion):
            return JsonResponse({
                "success": False,
                "upgradeRequired": True,
                "message": "Upgrade your plan to switch companions.",
            }, status=403)

        profile.active_companion = companion
        sync_legacy_companion_fields(profile)
        profile.save()

    return companion_response(
        profile,
        "Active companion changed successfully!"
    )


# =====================================================
# REMOVE COMPANION
# =====================================================

@require_POST
@csrf_protect
def remove_companion(request):
    if not request.user.is_authenticated:
        return JsonResponse({
            "success": False,
            "message": "Please log in first.",
        }, status=401)

    data = load_json(request)

    if data is None:
        return JsonResponse({
            "success": False,
            "message": "Invalid request data.",
        }, status=400)

    companion = data.get("companion")

    if not isinstance(companion, str):
        return JsonResponse({
            "success": False,
            "message": "Invalid companion.",
        }, status=400)

    with transaction.atomic():
        profile = Profile.objects.select_for_update().get(
            user=request.user
        )

        refresh_profile(profile)
        initialize_companions(profile)

        if profile.plan == "free":
            return JsonResponse({
                "success": False,
                "upgradeRequired": True,
                "message": (
                    "Your Free plan does not allow removing companions."
                ),
            }, status=403)

        if companion not in profile.selected_companions:
            return JsonResponse({
                "success": False,
                "message": "You do not have this companion.",
            }, status=404)

        if not can_access_companion(profile, companion):

            return JsonResponse({
                "success": False,
                "upgradeRequired": True,
                "message": (
                    "This companion is locked under your current plan."
                ),
            }, status=403)

        if len(profile.selected_companions) <= 1:
            return JsonResponse({
                "success": False,
                "message": "You must keep at least one companion.",
            }, status=400)

        if not consume_replacement(profile):
            return JsonResponse({
                "success": False,
                "replacementLimitReached": True,
                "message": (
                    "You have used your two companion replacements "
                    "for this month. Your allowance resets next month."
                ),
                **get_replacement_details(profile),
            }, status=403)

        profile.selected_companions.remove(companion)
        profile.companion_settings.pop(companion, None)

        if profile.active_companion == companion:
            profile.active_companion = profile.selected_companions[0]

        sync_legacy_companion_fields(profile)
        profile.save()

    return companion_response(
        profile,
        "Companion removed successfully!"
    )


# =====================================================
# REPLACE COMPANION
# =====================================================

@require_POST
@csrf_protect
def replace_companion(request):
    if not request.user.is_authenticated:
        return JsonResponse({
            "success": False,
            "message": "Please log in first.",
        }, status=401)

    data = load_json(request)

    if data is None:
        return JsonResponse({
            "success": False,
            "message": "Invalid request data.",
        }, status=400)

    old_companion = data.get("oldCompanion")
    new_companion = data.get("newCompanion")

    if (
        not isinstance(old_companion, str)
        or not isinstance(new_companion, str)
        or old_companion not in AVAILABLE_COMPANIONS
        or new_companion not in AVAILABLE_COMPANIONS
    ):
        return JsonResponse({
            "success": False,
            "message": "Invalid companion selection.",
        }, status=400)

    if old_companion == new_companion:
        return JsonResponse({
            "success": False,
            "message": "Choose a different companion to replace.",
        }, status=400)

    with transaction.atomic():
        profile = Profile.objects.select_for_update().get(
            user=request.user
        )

        refresh_profile(profile)
        initialize_companions(profile)

        if profile.plan == "free":
            return JsonResponse({
                "success": False,
                "upgradeRequired": True,
                "message": "Upgrade your plan to replace companions.",
            }, status=403)

        if old_companion not in profile.selected_companions:
            return JsonResponse({
                "success": False,
                "message": "You do not have the companion being replaced.",
            }, status=404)

        if not can_access_companion(profile, old_companion):

            return JsonResponse({
                "success": False,
                "upgradeRequired": True,
                "message": (
                    "This companion is locked under your current plan."
                ),
            }, status=403)

        if new_companion in profile.selected_companions:
            return JsonResponse({
                "success": False,
                "message": "You already have the new companion.",
            }, status=409)

        if not consume_replacement(profile):
            return JsonResponse({
                "success": False,
                "replacementLimitReached": True,
                "message": (
                    "You have used your two companion replacements "
                    "for this month. Upgrade to Premium for unlimited replacements."
                ),
                **get_replacement_details(profile),
            }, status=403)

        index = profile.selected_companions.index(old_companion)
        profile.selected_companions[index] = new_companion

        profile.companion_settings.pop(old_companion, None)

        profile.companion_settings[new_companion] = (
            default_companion_settings(new_companion)
        )

        if profile.active_companion == old_companion:
            profile.active_companion = new_companion

        sync_legacy_companion_fields(profile)
        profile.save()

    return companion_response(
        profile,
        "Your companion has been replaced successfully!"
    )


# =====================================================
# UPDATE COMPANION SETTINGS
# =====================================================

@require_POST
@csrf_protect
def update_companion_settings(request):
    if not request.user.is_authenticated:
        return JsonResponse({
            "success": False,
            "message": "Please log in first.",
        }, status=401)

    data = load_json(request)

    if data is None:
        return JsonResponse({
            "success": False,
            "message": "Invalid request data.",
        }, status=400)

    companion = data.get("companion")

    if not isinstance(companion, str) or companion not in AVAILABLE_COMPANIONS:
        return JsonResponse({
            "success": False,
            "message": "Invalid companion.",
        }, status=400)

    with transaction.atomic():
        profile = Profile.objects.select_for_update().get(
            user=request.user
        )

        refresh_profile(profile)
        initialize_companions(profile)

        if companion not in profile.selected_companions:
            return JsonResponse({
                "success": False,
                "message": "You do not have this companion.",
            }, status=403)

        if not can_access_companion(profile, companion):

            return JsonResponse({
                "success": False,
                "upgradeRequired": True,
                "message": (
                    "This companion is locked under your current plan."
                ),
            }, status=403)

        settings_data = get_companion_settings(
            profile,
            companion
        )

        if "name" in data:
            name = data["name"]

            if not isinstance(name, str) or len(name) > 100:
                return JsonResponse({
                    "success": False,
                    "message": "Companion name must be 100 characters or fewer.",
                }, status=400)

            settings_data["name"] = name.strip() or companion

        if "personality" in data:
            personality = data["personality"]

            if (
                not isinstance(personality, list)
                or not all(
                    isinstance(item, str)
                    and item in PERSONALITY_OPTIONS
                    for item in personality
                )
            ):
                return JsonResponse({
                    "success": False,
                    "message": "Invalid personality selection.",
                }, status=400)

            settings_data["personality"] = personality

        if "communicationStyle" in data:
            style = data["communicationStyle"]

            if (
                not isinstance(style, str)
                or style not in COMMUNICATION_OPTIONS
            ):
                return JsonResponse({
                    "success": False,
                    "message": "Invalid communication style.",
                }, status=400)

            settings_data["communicationStyle"] = style

        if "customInstructions" in data:
            instructions = data["customInstructions"]

            if (
                not isinstance(instructions, str)
                or len(instructions) > 500
            ):
                return JsonResponse({
                    "success": False,
                    "message": (
                        "Custom instructions must be 500 characters or fewer."
                    ),
                }, status=400)

            settings_data["customInstructions"] = instructions

        profile.companion_settings[companion] = settings_data

        if profile.active_companion == companion:
            sync_legacy_companion_fields(profile)

        profile.save()

    return companion_response(
        profile,
        "Companion customization saved successfully!"
    )


# =====================================================
# CREATE CONVERSATION
# =====================================================
# =====================================================
# CREATE COMPANION-SPECIFIC CONVERSATION
# =====================================================

@require_POST
@csrf_protect
def create_conversation(request):
    if not request.user.is_authenticated:
        return JsonResponse({
            "success": False,
            "message": "Please log in first.",
        }, status=401)

    Profile.objects.get_or_create(user=request.user)

    with transaction.atomic():
        profile = Profile.objects.select_for_update().get(
            user=request.user
        )

        refresh_profile(profile)
        initialize_companions(profile)

        if not profile.active_companion:
            return JsonResponse({
                "success": False,
                "message": "Please select a companion first.",
            }, status=400)

        if not can_access_companion(
            profile,
            profile.active_companion,
        ):

            return JsonResponse({
                "success": False,
                "upgradeRequired": True,
                "message": "Your active companion is locked.",
            }, status=403)

        conversation = Conversation.objects.create(
            user=request.user,
            companion=profile.active_companion,
        )

    return JsonResponse({
        "success": True,
        "conversation": {
            "id": conversation.id,
            "title": conversation.title,
            "companion": conversation.companion,
            "createdAt": conversation.created_at.isoformat(),
        }
    }, status=201)

# =====================================================
# GET USER CONVERSATIONS + SEARCH
# =====================================================
# =====================================================
# GET ACTIVE COMPANION CONVERSATIONS + SEARCH
# =====================================================

@require_GET
def get_conversations(request):
    if not request.user.is_authenticated:
        return JsonResponse({
            "success": False,
            "message": "Please log in first.",
        }, status=401)

    Profile.objects.get_or_create(user=request.user)

    with transaction.atomic():
        profile = Profile.objects.select_for_update().get(
            user=request.user
        )

        refresh_profile(profile)
        initialize_companions(profile)

        active_companion = profile.active_companion

        if active_companion and not can_access_companion(
            profile,
            active_companion,
        ):

            return JsonResponse({
                "success": False,
                "upgradeRequired": True,
                "message": "Your active companion is locked.",
            }, status=403)

    if not active_companion:
        return JsonResponse({
            "success": True,
            "activeCompanion": "",
            "conversations": [],
        })

    search = request.GET.get("search", "").strip()

    conversations = Conversation.objects.filter(
        user=request.user,
        companion=active_companion,
    )

    if search:
        conversations = conversations.filter(
            Q(title__icontains=search) |
            Q(messages__content__icontains=search)
        ).distinct()

    results = []

    for conversation in conversations:
        last_message = conversation.messages.order_by(
            "-created_at"
        ).first()

        preview = "No messages yet."

        if last_message:
            preview = last_message.content[:120]

            if not preview and last_message.image_public_id:
                preview = "Image"

        results.append({
            "id": conversation.id,
            "title": conversation.title,
            "companion": conversation.companion,
            "createdAt": conversation.created_at.isoformat(),
            "updatedAt": conversation.updated_at.isoformat(),
            "preview": preview,
        })

    return JsonResponse({
        "success": True,
        "activeCompanion": active_companion,
        "conversations": results,
    })

# =====================================================
# SEND MESSAGE + IMAGE UPLOAD
# =====================================================

# =====================================================
# SEND MESSAGE + IMAGE UPLOAD
# =====================================================

@require_POST
@csrf_protect
def send_message(request, conversation_id):

    if not request.user.is_authenticated:
        return JsonResponse({
            "success": False,
            "message": "Please log in first.",
        }, status=401)

    uploaded_image = None
    uploaded_public_id = None
    user_message = None
    assistant_message = None
    usage_reserved = False
    reservation_date = None
    conversation = None

    try:

        # ======================================
        # READ REQUEST
        # ======================================

        if request.content_type and request.content_type.startswith(
            "multipart/form-data"
        ):

            content = request.POST.get("content", "")
            uploaded_image = request.FILES.get("image")

        else:

            data = load_json(request)

            if data is None:
                return JsonResponse({
                    "success": False,
                    "message": "Invalid request data.",
                }, status=400)

            content = data.get("content", "")

        if not isinstance(content, str):
            return JsonResponse({
                "success": False,
                "message": "Invalid message.",
            }, status=400)

        content = content.strip()

        if not content and not uploaded_image:
            return JsonResponse({
                "success": False,
                "message": "Write a message or select an image.",
            }, status=400)

        if len(content) > 10000:
            return JsonResponse({
                "success": False,
                "message": "Your message is too long.",
            }, status=400)

        # ======================================
        # VALIDATE IMAGE
        # ======================================

        image_format = None

        if uploaded_image:

            try:
                image_format = validate_image(uploaded_image)

            except ValueError as error:

                return JsonResponse({
                    "success": False,
                    "message": str(error),
                }, status=400)

            if not settings.ANTHROPIC_API_KEY:
                return JsonResponse({
                    "success": False,
                    "message": (
                        "Image understanding is temporarily unavailable. "
                        "Please try again later."
                    ),
                }, status=503)

        # ======================================
        # VERIFY CONVERSATION AND RESERVE USAGE
        # ======================================

        Profile.objects.get_or_create(user=request.user)

        with transaction.atomic():

            profile = Profile.objects.select_for_update().get(
                user=request.user
            )

            refresh_profile(profile)
            initialize_companions(profile)

            if not profile.active_companion:

                return JsonResponse({
                    "success": False,
                    "message": "Please select a companion first.",
                }, status=400)

            conversation = Conversation.objects.filter(
                id=conversation_id,
                user=request.user,
                companion=profile.active_companion,
            ).first()

            if conversation is None:

                return JsonResponse({
                    "success": False,
                    "message": (
                        "This conversation does not belong "
                        "to your active companion."
                    ),
                }, status=404)

            if not can_access_companion(
                profile,
                conversation.companion,
            ):

                return JsonResponse({
                    "success": False,
                    "upgradeRequired": True,
                    "message": (
                        "This companion is locked under your current plan."
                    ),
                }, status=403)

            plan_details = get_plan_details(profile)
            daily_limit = plan_details["messages"]

            if profile.messages_used >= daily_limit:

                return JsonResponse({
                    "success": False,
                    "limitReached": True,
                    "message": (
                        "You've reached your daily message limit. "
                        "Your allowance resets tomorrow."
                    ),
                    "plan": profile.plan,
                    "dailyLimit": daily_limit,
                }, status=429)

            profile.messages_used += 1

            profile.save(update_fields=[
                "messages_used",
                "active_companion",
                "companion_settings",
                "companion_name",
                "companion_personality",
                "communication_style",
                "custom_instructions",
            ])

            reservation_date = profile.usage_date
            usage_reserved = True

        # ======================================
        # UPLOAD IMAGE
        # ======================================

        if uploaded_image:

            upload_result = upload_chat_image(
                uploaded_image,
                request.user.id,
                conversation.id,
            )

            uploaded_public_id = upload_result["public_id"]
            image_format = upload_result["format"]

        # ======================================
        # DETERMINE MESSAGE TYPE
        # ======================================

        message_type = "text"

        if uploaded_image and content:
            message_type = "mixed"

        elif uploaded_image:
            message_type = "image"

        # ======================================
        # SAVE USER MESSAGE
        # ======================================

        user_message = Message.objects.create(
            conversation=conversation,
            role="user",
            content=content,
            image_public_id=uploaded_public_id or "",
            image_format=image_format or "",
            message_type=message_type,
        )

        # ======================================
        # GENERATE AI RESPONSE
        # ======================================

        # BUDDIES UNIFIED MEMORY PIPELINE

        from .memory_pipeline import process_message_memory

        memory_result = process_message_memory(
            user=request.user,
            message=content,
        )

        memory_acknowledgement = memory_result[
            "acknowledgement"
        ]

        if memory_acknowledgement:

            companion_text = memory_acknowledgement

            if uploaded_image:

                companion_text += (
                    "\n\n"
                    "Please send your image separately "
                    "if you would like me to analyze it."
                )

        elif settings.ANTHROPIC_API_KEY:

            ai_result = generate_ai_response(
                profile,
                conversation,
            )

            companion_text = ai_result["text"]

        else:

            companion_text = generate_response(
                profile,
                conversation,
            )

        if (
            not isinstance(companion_text, str)
            or not companion_text.strip()
        ):

            raise RuntimeError(
                "The companion returned an empty response."
            )

        # ======================================
        # SAVE ASSISTANT MESSAGE
        # ======================================

        assistant_message = Message.objects.create(
            conversation=conversation,
            role="assistant",
            content=companion_text,
            message_type="text",
        )

        # ======================================
        # UPDATE CONVERSATION TITLE
        # ======================================

        if conversation.title == "New Conversation":

            conversation.title = (
                content[:50]
                if content
                else "Image conversation"
            )

        conversation.save()

        # ======================================
        # GENERATE SECURE IMAGE URL
        # ======================================

        image_url = None

        if uploaded_public_id:

            try:

                image_url = get_secure_image_url(
                    uploaded_public_id,
                    image_format,
                )

            except Exception as error:

                print("IMAGE URL ERROR:", error)

        # ======================================
        # UPDATED USAGE
        # ======================================

        profile.refresh_from_db()

        plan_details = get_plan_details(profile)
        daily_limit = plan_details["messages"]

        return JsonResponse({

            "success": True,

            "user_message": {
                "id": user_message.id,
                "role": user_message.role,
                "content": user_message.content,
                "messageType": user_message.message_type,
                "imageUrl": image_url,
                "createdAt": user_message.created_at.isoformat(),
            },

            "assistant_message": {
                "id": assistant_message.id,
                "role": assistant_message.role,
                "content": assistant_message.content,
                "messageType": assistant_message.message_type,
                "imageUrl": None,
                "createdAt": assistant_message.created_at.isoformat(),
            },

            "messageType": message_type,
            "imageUrl": image_url,

            "usage": {
                "messagesUsed": profile.messages_used,
                "dailyLimit": daily_limit,
                "messagesRemaining": max(
                    0,
                    daily_limit - profile.messages_used,
                ),
            },

        }, status=201)

    except Exception as error:

        print("CHAT ERROR:", error)

        # ======================================
        # CLEAN UP DATABASE MESSAGES
        # ======================================

        try:

            if assistant_message:
                assistant_message.delete()

            if user_message:
                user_message.delete()

        except Exception as cleanup_error:

            print("MESSAGE CLEANUP ERROR:", cleanup_error)

        # ======================================
        # CLEAN UP CLOUDINARY IMAGE
        # ======================================

        if uploaded_public_id:

            try:

                delete_chat_image(uploaded_public_id)

            except Exception as cleanup_error:

                print("IMAGE CLEANUP ERROR:", cleanup_error)

        # ======================================
        # REFUND MESSAGE USAGE
        # ======================================

        if usage_reserved:

            try:

                with transaction.atomic():

                    locked_profile = Profile.objects.select_for_update().get(
                        user=request.user
                    )

                    # Only refund usage reserved for today's date.
                    if (
                        reservation_date is not None
                        and locked_profile.usage_date == reservation_date
                    ):

                        locked_profile.messages_used = max(
                            0,
                            locked_profile.messages_used - 1,
                        )

                        locked_profile.save(update_fields=[
                            "messages_used",
                        ])

            except Exception as refund_error:

                print("USAGE REFUND ERROR:", refund_error)

        return JsonResponse({
            "success": False,
            "message": (
                "Unable to process your message. Please try again."
            ),
        }, status=500)
        


# =====================================================
# GET CONVERSATION MESSAGES + IMAGE URLS
# =====================================================
# =====================================================
# GET ACTIVE COMPANION MESSAGES + IMAGE URLS
# =====================================================

@require_GET
def get_messages(request, conversation_id):
    if not request.user.is_authenticated:
        return JsonResponse({
            "success": False,
            "message": "Please log in first.",
        }, status=401)

    Profile.objects.get_or_create(user=request.user)

    with transaction.atomic():
        profile = Profile.objects.select_for_update().get(
            user=request.user
        )

        refresh_profile(profile)
        initialize_companions(profile)

        active_companion = profile.active_companion

        if active_companion and not can_access_companion(
            profile,
            active_companion,
        ):

            return JsonResponse({
                "success": False,
                "upgradeRequired": True,
                "message": "Your active companion is locked.",
            }, status=403)

    if not active_companion:
        return JsonResponse({
            "success": False,
            "message": "Please select a companion first.",
        }, status=400)

    conversation = get_object_or_404(
        Conversation,
        id=conversation_id,
        user=request.user,
        companion=active_companion,
    )

    messages = conversation.messages.all().order_by("created_at")

    results = []

    for message in messages:

        image_url = None

        if message.image_public_id and message.image_format:

            try:
                image_url = get_secure_image_url(
                    message.image_public_id,
                    message.image_format
                )

            except Exception as error:
                print("IMAGE HISTORY ERROR:", error)

        results.append({
            "id": message.id,
            "role": message.role,
            "content": message.content,
            "messageType": message.message_type,
            "imageUrl": image_url,
            "createdAt": message.created_at.isoformat(),
        })

    return JsonResponse({
        "success": True,
        "companion": active_companion,
        "messages": results,
    })


# =====================================================
# DELETE CONVERSATION + CLOUDINARY IMAGES
# =====================================================

@require_POST
@csrf_protect
def delete_conversation(request, conversation_id):
    if not request.user.is_authenticated:
        return JsonResponse({
            "success": False,
            "message": "Please log in first.",
        }, status=401)

    conversation = get_object_or_404(
        Conversation,
        id=conversation_id,
        user=request.user
    )

    image_ids = list(
        conversation.messages.exclude(
            image_public_id=""
        ).values_list(
            "image_public_id",
            flat=True
        )
    )

    conversation.delete()

    for public_id in image_ids:
        try:
            delete_chat_image(public_id)
        except Exception as error:
            print("CLOUDINARY DELETE ERROR:", error)

    return JsonResponse({
        "success": True,
        "message": "Conversation deleted successfully.",
    })


# =====================================================
# GET USER MEMORIES
# =====================================================

@require_GET
def get_memories(request):
    if not request.user.is_authenticated:
        return JsonResponse({
            "success": False,
            "message": "Please log in first.",
        }, status=401)

    memories = CompanionMemory.objects.filter(
        user=request.user
    ).order_by("-updated_at")

    results = []

    for memory in memories:
        results.append({
            "id": memory.id,
            "type": memory.memory_type,
            "content": memory.content,
            "createdAt": memory.created_at.isoformat(),
        })

    return JsonResponse({
        "success": True,
        "memories": results,
    })


# =====================================================
# DELETE ONE MEMORY
# =====================================================

@require_POST
@csrf_protect
def delete_memory(request, memory_id):
    if not request.user.is_authenticated:
        return JsonResponse({
            "success": False,
            "message": "Please log in first.",
        }, status=401)

    memory = get_object_or_404(
        CompanionMemory,
        id=memory_id,
        user=request.user
    )

    memory.delete()

    return JsonResponse({
        "success": True,
        "message": "Memory deleted successfully.",
    })


# =====================================================
# CLEAR ALL MEMORIES
# =====================================================

@require_POST
@csrf_protect
def clear_memories(request):
    if not request.user.is_authenticated:
        return JsonResponse({
            "success": False,
            "message": "Please log in first.",
        }, status=401)

    CompanionMemory.objects.filter(
        user=request.user
    ).delete()

    return JsonResponse({
        "success": True,
        "message": "All memories have been cleared.",
    })
# ==========================================
# CHANGE PASSWORD
# ==========================================

@require_POST
@csrf_protect
@login_required
def change_password(request):

    try:
        data = json.loads(request.body or "{}")

        current_password = data.get("currentPassword", "")
        new_password = data.get("newPassword", "")
        confirm_password = data.get("confirmPassword", "")

        if not current_password or not new_password or not confirm_password:
            return JsonResponse({
                "success": False,
                "message": "Please complete all password fields."
            }, status=400)

        if not request.user.check_password(current_password):
            return JsonResponse({
                "success": False,
                "message": "Your current password is incorrect."
            }, status=400)

        if new_password != confirm_password:
            return JsonResponse({
                "success": False,
                "message": "Your new passwords do not match."
            }, status=400)

        if current_password == new_password:
            return JsonResponse({
                "success": False,
                "message": "Your new password must be different."
            }, status=400)

        try:
            validate_password(new_password, user=request.user)
        except ValidationError as error:
            return JsonResponse({
                "success": False,
                "message": " ".join(error.messages)
            }, status=400)

        request.user.set_password(new_password)
        request.user.save()

        update_session_auth_hash(request, request.user)

        return JsonResponse({
            "success": True,
            "message": "Your password has been changed successfully."
        })

    except (json.JSONDecodeError, TypeError):
        return JsonResponse({
            "success": False,
            "message": "Invalid request."
        }, status=400)


# ==========================================
# LOG OUT
# ==========================================

@require_POST
@csrf_protect
@login_required
def user_logout(request):

    logout(request)

    return JsonResponse({
        "success": True,
        "message": "You have been logged out."
    })