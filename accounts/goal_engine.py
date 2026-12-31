from django.db import transaction
from django.utils import timezone

from .models import CompanionGoal, GoalProgress

from .memory_engine import (
    normalize_text,
    clean_memory_content,
    is_sensitive,
    extract_keywords,
)


VALID_GOAL_STATUSES = {
    "active",
    "paused",
    "completed",
    "abandoned",
}

GOAL_CONTEXT_LIMITS = {
    "free": 2,
    "standard": 5,
    "premium": 10,
}

MAX_GOAL_LENGTH = 200
MAX_PROGRESS_LENGTH = 500
MAX_GOAL_DESCRIPTION = 1000


# ==========================================
# PRIVACY VALIDATION
# ==========================================

def validate_goal_content(content, max_length):

    content = clean_memory_content(content)

    if not content:
        raise ValueError("Content cannot be empty.")

    if len(content) > max_length:
        raise ValueError("Content is too long.")

    if is_sensitive(content):
        raise ValueError(
            "Sensitive information cannot be stored."
        )

    normalized = normalize_text(content)

    privacy_requests = (
        "don't remember",
        "do not remember",
        "don't save",
        "do not save",
        "forget this",
        "don't store",
        "do not store",
        "keep this private",
    )

    if any(
        phrase in normalized
        for phrase in privacy_requests
    ):
        raise ValueError(
            "Content contains a privacy request."
        )

    return content


# ==========================================
# CREATE OR RETRIEVE GOAL
# ==========================================

@transaction.atomic
def create_goal(
    user,
    title,
    description="",
    companion_type="",
):

    title = validate_goal_content(
        title,
        MAX_GOAL_LENGTH,
    )

    if description:
        description = validate_goal_content(
            description,
            MAX_GOAL_DESCRIPTION,
        )

    normalized_title = normalize_text(title)

    if len(normalized_title) > 250:
        raise ValueError("Normalized goal is too long.")

    goal, created = CompanionGoal.objects.get_or_create(

        user=user,

        normalized_title=normalized_title,

        defaults={
            "title": title,
            "description": description,
            "companion_type": str(companion_type or "")[:100],
            "status": "active",
        },
    )

    return goal, created


# ==========================================
# RETRIEVE USER GOAL
# ==========================================

def get_goal(user, goal_id):

    return CompanionGoal.objects.filter(
        user=user,
        pk=goal_id,
    ).first()


# ==========================================
# LIST USER GOALS
# ==========================================

def list_goals(user, status=None):

    goals = CompanionGoal.objects.filter(
        user=user,
    )

    if status is not None:

        if status not in VALID_GOAL_STATUSES:
            raise ValueError("Invalid goal status.")

        goals = goals.filter(status=status)

    return goals.order_by("-updated_at", "-id")


# ==========================================
# RECORD GOAL PROGRESS
# ==========================================

@transaction.atomic
def add_goal_progress(user, goal_id, content):

    content = validate_goal_content(
        content,
        MAX_PROGRESS_LENGTH,
    )

    goal = CompanionGoal.objects.select_for_update().get(
        user=user,
        pk=goal_id,
    )

    if goal.status != "active":
        raise ValueError(
            "Progress can only be added to active goals."
        )

    normalized_content = normalize_text(content)

    for update in goal.progress_updates.all().iterator():

        if normalize_text(update.content) == normalized_content:
            return update

    progress = GoalProgress.objects.create(
        goal=goal,
        content=content,
    )

    goal.save(update_fields=["updated_at"])

    return progress


# ==========================================
# UPDATE GOAL STATUS
# ==========================================

@transaction.atomic
def update_goal_status(user, goal_id, status):

    if status not in VALID_GOAL_STATUSES:
        raise ValueError("Invalid goal status.")

    goal = CompanionGoal.objects.select_for_update().get(
        user=user,
        pk=goal_id,
    )

    if goal.status == status:
        return goal

    goal.status = status

    goal.completed_at = (
        timezone.now()
        if status == "completed"
        else None
    )

    goal.save(update_fields=[
        "status",
        "completed_at",
        "updated_at",
    ])

    return goal


# ==========================================
# DELETE GOAL
# ==========================================

def delete_goal(user, goal_id):

    goal = get_goal(user, goal_id)

    if not goal:
        return False

    goal.delete()

    return True


# ==========================================
# CLEAR ALL USER GOALS
# ==========================================

def clear_goals(user):

    goals = CompanionGoal.objects.filter(
        user=user,
    )

    count = goals.count()

    goals.delete()

    return count


# ==========================================
# GOAL RELEVANCE
# ==========================================

def calculate_goal_relevance(goal, query):

    query_keywords = extract_keywords(query)

    goal_keywords = extract_keywords(
        goal.title + " " + goal.description
    )

    if not query_keywords or not goal_keywords:
        return 0.0

    overlap = query_keywords.intersection(
        goal_keywords
    )

    if not overlap:
        return 0.0

    return len(overlap) / len(goal_keywords)


# ==========================================
# RETRIEVE RELEVANT GOALS
# ==========================================

def get_relevant_goals(user, query, plan="free"):

    if not isinstance(query, str):
        return []

    if not query.strip():
        return []

    limit = GOAL_CONTEXT_LIMITS.get(plan, 2)

    normalized_query = normalize_text(query)

    explicit_recall = any(
        phrase in normalized_query
        for phrase in (
            "my goals",
            "my progress",
            "what am i working on",
            "what goals",
        )
    )

    candidates = list(
        list_goals(user, status="active")[:200]
    )

    safe_candidates = [
        goal
        for goal in candidates
        if not is_sensitive(
            goal.title + " " + goal.description
        )
    ]

    if explicit_recall:
        return safe_candidates[:limit]

    scored = []

    for goal in safe_candidates:

        score = calculate_goal_relevance(
            goal,
            query,
        )

        if score > 0:
            scored.append((score, goal))

    scored.sort(
        key=lambda item: (
            item[0],
            item[1].updated_at,
            item[1].pk,
        ),
        reverse=True,
    )

    return [
        goal
        for score, goal in scored[:limit]
    ]


# ==========================================
# BUILD STRUCTURED GOAL CONTEXT
# ==========================================

def build_goal_context(user, query, plan="free"):

    goals = get_relevant_goals(
        user,
        query,
        plan,
    )

    progress_limit = {
        "free": 1,
        "standard": 3,
        "premium": 5,
    }.get(plan, 1)

    context = []

    for goal in goals:

        progress = [
            update.content
            for update in goal.progress_updates.all()[:progress_limit]
            if not is_sensitive(update.content)
        ]

        context.append({

            "title": goal.title,

            "description": goal.description,

            "status": goal.status,

            "progress": progress,

            "updated_at": goal.updated_at.isoformat(),
        })

    return context
