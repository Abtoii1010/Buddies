import json

from django.http import JsonResponse
from django.views.decorators.http import require_http_methods

from .goal_engine import (
    create_goal,
    get_goal,
    list_goals,
    add_goal_progress,
    update_goal_status,
    delete_goal,
    clear_goals,
    VALID_GOAL_STATUSES,
)

from .goal_preferences import get_goal_preferences


def error_response(message, status=400):

    return JsonResponse({
        "success": False,
        "message": message,
    }, status=status)


def read_json(request):

    try:
        data = json.loads(request.body or b"{}")
    except (ValueError, UnicodeDecodeError):
        raise ValueError("Invalid JSON request.")

    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object.")

    return data


def serialize_progress(progress):

    return {
        "id": progress.pk,
        "content": progress.content,
        "createdAt": progress.created_at.isoformat(),
    }


def serialize_goal(goal, include_progress=False):

    result = {
        "id": goal.pk,
        "title": goal.title,
        "description": goal.description,
        "companionType": goal.companion_type,
        "status": goal.status,
        "createdAt": goal.created_at.isoformat(),
        "updatedAt": goal.updated_at.isoformat(),
        "completedAt": (
            goal.completed_at.isoformat()
            if goal.completed_at else None
        ),
    }

    if include_progress:

        result["progress"] = [
            serialize_progress(progress)
            for progress in goal.progress_updates.all()[:100]
        ]

    return result


def serialize_preferences(preferences):

    return {
        "automaticTracking": (
            preferences.automatic_tracking
        ),
        "contextualFollowups": (
            preferences.contextual_followups
        ),
    }


@require_http_methods(["GET", "POST"])
def goals_view(request):

    if not request.user.is_authenticated:
        return error_response("Authentication required.", 401)

    if request.method == "GET":

        status = request.GET.get("status")

        if status and status not in VALID_GOAL_STATUSES:
            return error_response("Invalid goal status.")

        goals = list_goals(
            request.user,
            status=status or None,
        )

        return JsonResponse({
            "success": True,
            "goals": [
                serialize_goal(goal)
                for goal in goals[:200]
            ],
        })

    try:

        data = read_json(request)

        title = data.get("title", "")
        description = data.get("description", "")

        if not isinstance(title, str):
            raise ValueError("Invalid goal title.")

        if not isinstance(description, str):
            raise ValueError("Invalid description.")

        goal, created = create_goal(
            user=request.user,
            title=title,
            description=description,
        )

    except ValueError as exc:
        return error_response(str(exc))

    return JsonResponse({
        "success": True,
        "created": created,
        "goal": serialize_goal(goal),
    }, status=201 if created else 200)


@require_http_methods(["GET"])
def goal_detail_view(request, goal_id):

    if not request.user.is_authenticated:
        return error_response("Authentication required.", 401)

    goal = get_goal(request.user, goal_id)

    if goal is None:
        return error_response("Goal not found.", 404)

    return JsonResponse({
        "success": True,
        "goal": serialize_goal(
            goal,
            include_progress=True,
        ),
    })


@require_http_methods(["POST"])
def goal_progress_view(request, goal_id):

    if not request.user.is_authenticated:
        return error_response("Authentication required.", 401)

    if get_goal(request.user, goal_id) is None:
        return error_response("Goal not found.", 404)

    try:

        data = read_json(request)
        content = data.get("content", "")

        if not isinstance(content, str):
            raise ValueError("Invalid progress content.")

        progress = add_goal_progress(
            request.user,
            goal_id,
            content,
        )

    except ValueError as exc:
        return error_response(str(exc))

    return JsonResponse({
        "success": True,
        "progress": serialize_progress(progress),
    })


@require_http_methods(["POST"])
def goal_status_view(request, goal_id):

    if not request.user.is_authenticated:
        return error_response("Authentication required.", 401)

    if get_goal(request.user, goal_id) is None:
        return error_response("Goal not found.", 404)

    try:

        data = read_json(request)
        status = data.get("status")

        if not isinstance(status, str):
            raise ValueError("Invalid goal status.")

        goal = update_goal_status(
            request.user,
            goal_id,
            status,
        )

    except ValueError as exc:
        return error_response(str(exc))

    return JsonResponse({
        "success": True,
        "goal": serialize_goal(goal),
    })


@require_http_methods(["POST"])
def goal_delete_view(request, goal_id):

    if not request.user.is_authenticated:
        return error_response("Authentication required.", 401)

    deleted = delete_goal(
        request.user,
        goal_id,
    )

    if not deleted:
        return error_response("Goal not found.", 404)

    return JsonResponse({
        "success": True,
        "message": "Goal deleted.",
    })


@require_http_methods(["POST"])
def goals_clear_view(request):

    if not request.user.is_authenticated:
        return error_response("Authentication required.", 401)

    try:
        data = read_json(request)
    except ValueError as exc:
        return error_response(str(exc))

    if data.get("confirm") is not True:
        return error_response(
            "Confirmation is required."
        )

    deleted = clear_goals(request.user)

    return JsonResponse({
        "success": True,
        "deleted": deleted,
    })


@require_http_methods(["GET", "POST"])
def goal_preferences_view(request):

    if not request.user.is_authenticated:
        return error_response("Authentication required.", 401)

    preferences = get_goal_preferences(
        request.user
    )

    if request.method == "POST":

        try:

            data = read_json(request)

            fields = {
                "automaticTracking": "automatic_tracking",
                "contextualFollowups": "contextual_followups",
            }

            updates = {}

            for key, field in fields.items():

                if key not in data:
                    continue

                if type(data[key]) is not bool:
                    raise ValueError(
                        f"{key} must be true or false."
                    )

                updates[field] = data[key]

            for field, value in updates.items():
                setattr(preferences, field, value)

            if updates:
                preferences.save(
                    update_fields=[
                        *updates.keys(),
                        "updated_at",
                    ]
                )

        except ValueError as exc:
            return error_response(str(exc))

    return JsonResponse({
        "success": True,
        "preferences": serialize_preferences(
            preferences
        ),
    })
