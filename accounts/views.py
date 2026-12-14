import json

from django.conf import settings
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.views.decorators.http import require_POST, require_GET
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from django.contrib.auth.models import User
from django.contrib.auth import login, authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_date

from .models import (
    Profile,
    Conversation,
    Message,
    CompanionMemory,
)

from .conversation_engine import generate_response
from .ai_engine import generate_ai_response


# =====================================================
# SUBSCRIPTION PLAN SETTINGS
# =====================================================

PLAN_LIMITS = {
    "free": {
        "messages": 30,
        "companions": 1,
        "voice_minutes": 0,
        "price": 0,
        "name": "Free",
    },

    "standard": {
        "messages": 80,
        "companions": 3,
        "voice_minutes": 20,
        "price": 14.99,
        "name": "Standard",
    },

    "premium": {
        "messages": 200,
        "companions": None,
        "voice_minutes": 60,
        "price": 29.99,
        "name": "Premium",
    },
}


# =====================================================
# HELPER: GET PLAN DETAILS
# =====================================================

def get_plan_details(profile):

    return PLAN_LIMITS.get(
        profile.plan,
        PLAN_LIMITS["free"]
    )


# =====================================================
# HELPER: REFRESH SUBSCRIPTION STATUS
# =====================================================

def refresh_subscription(profile):

    now = timezone.now()

    if profile.plan == "free":

        if profile.subscription_status != "free":

            profile.subscription_status = "free"

            profile.save(update_fields=[
                "subscription_status"
            ])

        return profile

    valid_status = profile.subscription_status in [
        "active",
        "cancelled",
    ]

    valid_expiry = (
        profile.subscription_expires_at is not None
        and profile.subscription_expires_at > now
    )

    if not valid_status or not valid_expiry:

        profile.plan = "free"

        profile.subscription_status = "expired"

        profile.save(update_fields=[
            "plan",
            "subscription_status",
        ])

    return profile


# =====================================================
# HELPER: RESET DAILY MESSAGE USAGE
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
# HELPER: RESET MONTHLY VOICE USAGE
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
# HELPER: REFRESH PROFILE
# =====================================================

def refresh_profile(profile):

    refresh_subscription(profile)

    reset_daily_usage(profile)

    reset_monthly_voice_usage(profile)

    return profile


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

    try:

        data = json.loads(request.body)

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

    except json.JSONDecodeError:

        return JsonResponse({
            "success": False,
            "message": "Invalid request data.",
        }, status=400)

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

    try:

        data = json.loads(request.body)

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

    except json.JSONDecodeError:

        return JsonResponse({
            "success": False,
            "message": "Invalid request data.",
        }, status=400)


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

    try:

        data = json.loads(request.body)

        if not isinstance(data, dict):

            return JsonResponse({
                "success": False,
                "message": "Invalid request data.",
            }, status=400)

        user = request.user

        with transaction.atomic():

            profile, created = Profile.objects.get_or_create(
                user=user
            )

            profile = refresh_profile(profile)

            selected_companions = data.get(
                "selectedCompanions",
                []
            )

            if not isinstance(selected_companions, list):

                return JsonResponse({
                    "success": False,
                    "message": "Invalid companion selection.",
                }, status=400)

            if not all(
                isinstance(item, str)
                for item in selected_companions
            ):

                return JsonResponse({
                    "success": False,
                    "message": "Invalid companion selection.",
                }, status=400)

            if len(selected_companions) != len(set(selected_companions)):

                return JsonResponse({
                    "success": False,
                    "message": "Duplicate companion selections are not allowed.",
                }, status=400)

            plan_details = get_plan_details(profile)

            companion_limit = plan_details["companions"]

            if (
                companion_limit is not None
                and len(selected_companions) > companion_limit
            ):

                return JsonResponse({
                    "success": False,
                    "message": (
                        f"Your {plan_details['name']} plan "
                        f"allows only {companion_limit} companion(s)."
                    ),
                }, status=403)

            first_name = data.get("firstName", "")

            last_name = data.get("lastName", "")

            if not isinstance(first_name, str) or not isinstance(last_name, str):

                return JsonResponse({
                    "success": False,
                    "message": "Invalid name information.",
                }, status=400)

            user.first_name = first_name.strip()

            user.last_name = last_name.strip()

            user.save(update_fields=[
                "first_name",
                "last_name",
            ])

            date_of_birth = data.get("dateOfBirth")

            if date_of_birth:

                parsed_date = parse_date(date_of_birth)

                if parsed_date is None:

                    return JsonResponse({
                        "success": False,
                        "message": "Invalid date of birth.",
                    }, status=400)

                profile.date_of_birth = parsed_date

            else:

                profile.date_of_birth = None

            profile.gender = data.get("gender", "")

            profile.selected_companions = selected_companions

            profile.companion_name = data.get(
                "companionCustomName",
                ""
            )

            profile.companion_personality = data.get(
                "companionPersonality",
                []
            )

            profile.communication_style = data.get(
                "communicationStyle",
                ""
            )

            profile.custom_instructions = data.get(
                "customInstructions",
                ""
            )

            profile.save()

        return JsonResponse({
            "success": True,
            "message": "Your Buddies profile has been saved!",
        })

    except json.JSONDecodeError:

        return JsonResponse({
            "success": False,
            "message": "Invalid request data.",
        }, status=400)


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

    profile, created = Profile.objects.get_or_create(
        user=request.user
    )

    profile = refresh_profile(profile)

    plan_details = get_plan_details(profile)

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

            "companionName": profile.companion_name,

            "companionPersonality": profile.companion_personality,

            "communicationStyle": profile.communication_style,

            "customInstructions": profile.custom_instructions,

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

            "voiceMinutesUsed": profile.voice_minutes_used,

            "monthlyVoiceLimit": monthly_voice_limit,

            "voiceMinutesRemaining": max(
                0,
                monthly_voice_limit - profile.voice_minutes_used
            ),

        }
    })


# =====================================================
# CREATE CONVERSATION
# =====================================================

@require_POST
@csrf_protect
def create_conversation(request):

    if not request.user.is_authenticated:

        return JsonResponse({
            "success": False,
            "message": "Please log in first.",
        }, status=401)

    conversation = Conversation.objects.create(
        user=request.user
    )

    return JsonResponse({

        "success": True,

        "conversation": {

            "id": conversation.id,

            "title": conversation.title,

            "createdAt": conversation.created_at.isoformat(),

        }

    }, status=201)


# =====================================================
# GET USER CONVERSATIONS + SEARCH
# =====================================================

@require_GET
def get_conversations(request):

    if not request.user.is_authenticated:

        return JsonResponse({
            "success": False,
            "message": "Please log in first.",
        }, status=401)

    search = request.GET.get("search", "").strip()

    conversations = Conversation.objects.filter(
        user=request.user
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

        results.append({

            "id": conversation.id,

            "title": conversation.title,

            "createdAt": conversation.created_at.isoformat(),

            "updatedAt": conversation.updated_at.isoformat(),

            "preview": (
                last_message.content[:120]
                if last_message else "No messages yet."
            )

        })

    return JsonResponse({

        "success": True,

        "conversations": results,

    })


# =====================================================
# SEND MESSAGE + CLAUDE INTEGRATION
# =====================================================

@require_POST
@csrf_protect
def send_message(request, conversation_id):

    if not request.user.is_authenticated:

        return JsonResponse({
            "success": False,
            "message": "Please log in first.",
        }, status=401)

    try:

        data = json.loads(request.body)

        if not isinstance(data, dict):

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

        if not content:

            return JsonResponse({
                "success": False,
                "message": "Message cannot be empty.",
            }, status=400)

        if len(content) > 10000:

            return JsonResponse({
                "success": False,
                "message": "Your message is too long.",
            }, status=400)

        conversation = get_object_or_404(
            Conversation,
            id=conversation_id,
            user=request.user
        )

        # RESERVE MESSAGE USAGE

        with transaction.atomic():

            profile = Profile.objects.select_for_update().get(
                user=request.user
            )

            refresh_profile(profile)

            plan_details = get_plan_details(profile)

            daily_limit = plan_details["messages"]

            if profile.messages_used >= daily_limit:

                return JsonResponse({

                    "success": False,

                    "limitReached": True,

                    "message": (
                        "You've reached your daily message limit. "
                        "Your allowance will reset tomorrow."
                    ),

                    "plan": profile.plan,

                    "dailyLimit": daily_limit,

                }, status=429)

            profile.messages_used += 1

            profile.save(update_fields=[
                "messages_used",
            ])

            user_message = Message.objects.create(
                conversation=conversation,
                role="user",
                content=content,
            )

        # GENERATE RESPONSE

        try:

            if settings.ANTHROPIC_API_KEY:

                ai_result = generate_ai_response(
                    profile,
                    conversation
                )

                companion_response = ai_result["text"]

            else:

                # Use the existing local engine until
                # an Anthropic API key is configured.

                companion_response = generate_response(
                    profile,
                    conversation
                )

            if (
                not isinstance(companion_response, str)
                or not companion_response.strip()
            ):

                raise ValueError("Empty companion response.")

        except Exception:

            # Refund the reserved message if generation fails.

            with transaction.atomic():

                locked_profile = Profile.objects.select_for_update().get(
                    user=request.user
                )

                locked_profile.messages_used = max(
                    0,
                    locked_profile.messages_used - 1
                )

                locked_profile.save(update_fields=[
                    "messages_used",
                ])

                user_message.delete()

            raise

        # SAVE ASSISTANT RESPONSE

        assistant_message = Message.objects.create(
            conversation=conversation,
            role="assistant",
            content=companion_response,
        )

        if conversation.title == "New Conversation":

            conversation.title = content[:50]

        conversation.save()

        # UPDATED USAGE

        profile.refresh_from_db()

        plan_details = get_plan_details(profile)

        daily_limit = plan_details["messages"]

        return JsonResponse({

            "success": True,

            "user_message": {

                "id": user_message.id,

                "role": user_message.role,

                "content": user_message.content,

                "createdAt": user_message.created_at.isoformat(),

            },

            "assistant_message": {

                "id": assistant_message.id,

                "role": assistant_message.role,

                "content": assistant_message.content,

                "createdAt": assistant_message.created_at.isoformat(),

            },

            "usage": {

                "messagesUsed": profile.messages_used,

                "dailyLimit": daily_limit,

                "messagesRemaining": max(
                    0,
                    daily_limit - profile.messages_used
                ),

            }

        }, status=201)

    except json.JSONDecodeError:

        return JsonResponse({
            "success": False,
            "message": "Invalid request data.",
        }, status=400)

    except Exception as error:

        print("CHAT ERROR:", error)

        return JsonResponse({
            "success": False,
            "message": "Unable to process your message.",
        }, status=500)


# =====================================================
# GET CONVERSATION MESSAGES
# =====================================================

@require_GET
def get_messages(request, conversation_id):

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

    messages = conversation.messages.all()

    results = []

    for message in messages:

        results.append({

            "id": message.id,

            "role": message.role,

            "content": message.content,

            "createdAt": message.created_at.isoformat(),

        })

    return JsonResponse({

        "success": True,

        "messages": results,

    })


# =====================================================
# DELETE CONVERSATION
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

    conversation.delete()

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