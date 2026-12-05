import json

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

from .models import Profile, Conversation, Message, CompanionMemory
from .conversation_engine import generate_response


# =====================================
# CSRF TOKEN
# =====================================
@ensure_csrf_cookie
def csrf_token(request):
    token = get_token(request)

    return JsonResponse({
        "success": True,
        "csrfToken": token
    })


# =====================================
# REGISTER
# =====================================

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
                "message": "Please enter your email and password."
            }, status=400)

        if User.objects.filter(email=email).exists():
            return JsonResponse({
                "success": False,
                "message": "An account with this email already exists."
            }, status=409)

        try:
            validate_password(password)
        except ValidationError as error:
            return JsonResponse({
                "success": False,
                "message": error.messages[0]
            }, status=400)

        with transaction.atomic():
            user = User.objects.create_user(
                username=email,
                email=email,
                password=password
            )

            Profile.objects.create(user=user)

        login(request, user)

        return JsonResponse({
            "success": True,
            "message": "Your Buddies account has been created!"
        }, status=201)

    except json.JSONDecodeError:
        return JsonResponse({
            "success": False,
            "message": "Invalid request data."
        }, status=400)

    except IntegrityError:
        return JsonResponse({
            "success": False,
            "message": "This account could not be created."
        }, status=400)


# =====================================
# LOGIN
# =====================================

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
            password=password
        )

        if user is None:
            return JsonResponse({
                "success": False,
                "message": "Invalid email or password."
            }, status=401)

        login(request, user)

        return JsonResponse({
            "success": True,
            "message": "Login successful!"
        })

    except json.JSONDecodeError:
        return JsonResponse({
            "success": False,
            "message": "Invalid request data."
        }, status=400)


# =====================================
# SAVE PROFILE
# =====================================

@require_POST
@csrf_protect
def save_profile(request):

    if not request.user.is_authenticated:
        return JsonResponse({
            "success": False,
            "message": "Please log in first."
        }, status=401)

    try:
        data = json.loads(request.body)

        user = request.user
        profile = user.profile

        user.first_name = data.get("firstName", "").strip()
        user.last_name = data.get("lastName", "").strip()
        user.save()

        profile.date_of_birth = data.get("dateOfBirth") or None
        profile.gender = data.get("gender", "")
        profile.selected_companions = data.get("selectedCompanions", [])
        profile.companion_name = data.get("companionCustomName", "")
        profile.companion_personality = data.get("companionPersonality", [])
        profile.communication_style = data.get("communicationStyle", "")
        profile.custom_instructions = data.get("customInstructions", "")

        profile.save()

        return JsonResponse({
            "success": True,
            "message": "Your Buddies profile has been saved!"
        })

    except json.JSONDecodeError:
        return JsonResponse({
            "success": False,
            "message": "Invalid request data."
        }, status=400)


# =====================================
# GET LOGGED-IN USER
# =====================================

@require_GET
def current_user(request):

    if not request.user.is_authenticated:
        return JsonResponse({
            "success": False,
            "message": "You are not logged in."
        }, status=401)

    user = request.user

    profile, created = Profile.objects.get_or_create(user=user)

    return JsonResponse({
        "success": True,
        "user": {
            "id": user.id,
            "email": user.email,
            "firstName": user.first_name,
            "lastName": user.last_name,
            "dateOfBirth": (
                profile.date_of_birth.isoformat()
                if profile.date_of_birth else None
            ),
            "gender": profile.gender,
            "selectedCompanions": profile.selected_companions,
            "companionName": profile.companion_name,
            "companionPersonality": profile.companion_personality,
            "communicationStyle": profile.communication_style,
            "customInstructions": profile.custom_instructions
        }
    })


# =====================================
# CREATE CONVERSATION
# =====================================

@require_POST
@csrf_protect
def create_conversation(request):

    if not request.user.is_authenticated:
        return JsonResponse({
            "success": False,
            "message": "Please log in first."
        }, status=401)

    conversation = Conversation.objects.create(
        user=request.user
    )

    return JsonResponse({
        "success": True,
        "conversation": {
            "id": conversation.id,
            "title": conversation.title,
            "createdAt": conversation.created_at.isoformat()
        }
    }, status=201)


# =====================================
# GET USER CONVERSATIONS + SEARCH
# =====================================

@require_GET
def get_conversations(request):

    if not request.user.is_authenticated:
        return JsonResponse({
            "success": False,
            "message": "Please log in first."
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
        "conversations": results
    })


# =====================================
# SEND MESSAGE + GENERATE RESPONSE
# =====================================

@require_POST
@csrf_protect
def send_message(request, conversation_id):

    if not request.user.is_authenticated:
        return JsonResponse({
            "success": False,
            "message": "Please log in first."
        }, status=401)

    try:
        data = json.loads(request.body)

        content = data.get("content", "").strip()

        if not content:
            return JsonResponse({
                "success": False,
                "message": "Message cannot be empty."
            }, status=400)

        conversation = get_object_or_404(
            Conversation,
            id=conversation_id,
            user=request.user
        )

        profile = Profile.objects.get(user=request.user)

        with transaction.atomic():

            # SAVE USER MESSAGE

            user_message = Message.objects.create(
                conversation=conversation,
                role="user",
                content=content
            )

            # GENERATE COMPANION RESPONSE

            companion_response = generate_response(
                profile,
                conversation
            )

            # SAVE COMPANION RESPONSE

            assistant_message = Message.objects.create(
                conversation=conversation,
                role="assistant",
                content=companion_response
            )

            # UPDATE CONVERSATION TITLE

            if conversation.title == "New Conversation":
                conversation.title = content[:50]

            conversation.save()

        return JsonResponse({
            "success": True,

            "user_message": {
                "id": user_message.id,
                "role": user_message.role,
                "content": user_message.content,
                "createdAt": user_message.created_at.isoformat()
            },

            "assistant_message": {
                "id": assistant_message.id,
                "role": assistant_message.role,
                "content": assistant_message.content,
                "createdAt": assistant_message.created_at.isoformat()
            }

        }, status=201)

    except json.JSONDecodeError:
        return JsonResponse({
            "success": False,
            "message": "Invalid request data."
        }, status=400)

    except Exception as error:
        print("CHAT ERROR:", error)

        return JsonResponse({
            "success": False,
            "message": "Unable to process your message."
        }, status=500)


# =====================================
# GET CONVERSATION MESSAGES
# =====================================

@require_GET
def get_messages(request, conversation_id):

    if not request.user.is_authenticated:
        return JsonResponse({
            "success": False,
            "message": "Please log in first."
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
            "createdAt": message.created_at.isoformat()
        })

    return JsonResponse({
        "success": True,
        "messages": results
    })


# =====================================
# DELETE CONVERSATION
# =====================================

@require_POST
@csrf_protect
def delete_conversation(request, conversation_id):

    if not request.user.is_authenticated:
        return JsonResponse({
            "success": False,
            "message": "Please log in first."
        }, status=401)

    conversation = get_object_or_404(
        Conversation,
        id=conversation_id,
        user=request.user
    )

    conversation.delete()

    return JsonResponse({
        "success": True,
        "message": "Conversation deleted successfully."
    })

# =====================================
# GET USER MEMORIES
# =====================================

@require_GET
def get_memories(request):

    if not request.user.is_authenticated:
        return JsonResponse({
            "success": False,
            "message": "Please log in first."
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
            "createdAt": memory.created_at.isoformat()
        })

    return JsonResponse({
        "success": True,
        "memories": results
    })


# =====================================
# DELETE ONE MEMORY
# =====================================

@require_POST
@csrf_protect
def delete_memory(request, memory_id):

    if not request.user.is_authenticated:
        return JsonResponse({
            "success": False,
            "message": "Please log in first."
        }, status=401)

    memory = get_object_or_404(
        CompanionMemory,
        id=memory_id,
        user=request.user
    )

    memory.delete()

    return JsonResponse({
        "success": True,
        "message": "Memory deleted successfully."
    })


# =====================================
# CLEAR ALL MEMORIES
# =====================================

@require_POST
@csrf_protect
def clear_memories(request):

    if not request.user.is_authenticated:
        return JsonResponse({
            "success": False,
            "message": "Please log in first."
        }, status=401)

    CompanionMemory.objects.filter(
        user=request.user
    ).delete()

    return JsonResponse({
        "success": True,
        "message": "All memories have been cleared."
    })