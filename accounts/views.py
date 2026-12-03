import json

from django.http import JsonResponse
from django.views.decorators.http import require_POST, require_GET
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from django.contrib.auth.models import User
from django.contrib.auth import login, authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from .models import Profile


@ensure_csrf_cookie
def csrf_token(request):
    return JsonResponse({"success": True})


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

    # Get profile or create one if missing
    profile, created = Profile.objects.get_or_create(
        user=user
    )

    return JsonResponse({
        "success": True,

        "user": {
            "id": user.id,
            "email": user.email,
            "firstName": user.first_name,
            "lastName": user.last_name,

            "dateOfBirth": profile.date_of_birth,
            "gender": profile.gender,

            "selectedCompanions": profile.selected_companions,
            "companionName": profile.companion_name,
            "companionPersonality": profile.companion_personality,
            "communicationStyle": profile.communication_style,
            "customInstructions": profile.custom_instructions
        }
    })