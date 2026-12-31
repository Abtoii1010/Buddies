import re

from django.db import transaction

from .goal_engine import (
    list_goals,
    add_goal_progress,
    update_goal_status,
)

from .goal_recognition import (
    can_process_goal_message,
    is_uncertain_goal,
)

from .memory_engine import (
    normalize_text,
    clean_memory_content,
    extract_keywords,
)


MAX_PROGRESS_EVENTS = 3


PROGRESS_PATTERNS = (

    (
        "milestone",
        r"^i (?:have )?(?:finished|completed|passed|"
        r"achieved|successfully completed)\s+(.+)$",
    ),

    (
        "progress",
        r"^i (?:have )?(?:started|learned|learnt|"
        r"practiced|practised|improved|made progress on)"
        r"\s+(.+)$",
    ),

    (
        "setback",
        r"^(?:i am|i'm) struggling with\s+(.+)$",
    ),

    (
        "setback",
        r"^i (?:failed|had difficulty with)\s+(.+)$",
    ),

)


STATUS_PATTERNS = (

    (
        "completed",
        r"^i (?:have )?(?:completed|achieved|finished)"
        r" my goal (?:to|of)\s+(.+)$",
    ),

    (
        "paused",
        r"^i (?:want to pause|have paused|paused)"
        r" my goal (?:to|of)\s+(.+)$",
    ),

    (
        "active",
        r"^i (?:want to resume|have resumed|resumed)"
        r" my goal (?:to|of)\s+(.+)$",
    ),

    (
        "abandoned",
        r"^i (?:want to abandon|have abandoned|abandoned)"
        r" my goal (?:to|of)\s+(.+)$",
    ),

)


UNCERTAIN_PROGRESS = (
    r"\bmight\b",
    r"\bperhaps\b",
    r"\bprobably\b",
    r"\btomorrow\b",
    r"\bnext week\b",
    r"\bplanning to\b",
    r"\bhoping to\b",
)


# ==========================================
# VALIDATE PROGRESS MESSAGE
# ==========================================

def can_process_progress(message):

    if not can_process_goal_message(message):
        return False

    if any(char in message for char in ('?', '"', '?', '?')):
        return False

    if is_uncertain_goal(message):
        return False

    normalized = normalize_text(message)

    if any(
        re.search(pattern, normalized)
        for pattern in UNCERTAIN_PROGRESS
    ):
        return False

    return True


# ==========================================
# EXTRACT PROGRESS EVENTS
# ==========================================

def extract_progress_events(message):

    if not can_process_progress(message):
        return []

    statements = re.split(
        r"[.!?;\n]+",
        message,
    )

    events = []

    for statement in statements:

        if len(events) >= MAX_PROGRESS_EVENTS:
            break

        statement = clean_memory_content(statement)

        if not statement:
            continue

        status_matched = False

        for status, pattern in STATUS_PATTERNS:

            match = re.fullmatch(
                pattern,
                statement,
                flags=re.IGNORECASE,
            )

            if not match:
                continue

            events.append({
                "type": "status",
                "status": status,
                "subject": clean_memory_content(
                    match.group(1)
                ),
                "content": statement,
            })

            status_matched = True
            break

        if status_matched:
            continue

        for event_type, pattern in PROGRESS_PATTERNS:

            match = re.fullmatch(
                pattern,
                statement,
                flags=re.IGNORECASE,
            )

            if not match:
                continue

            events.append({
                "type": event_type,
                "subject": clean_memory_content(
                    match.group(1)
                ),
                "content": statement,
            })

            break

    return events


# ==========================================
# MATCH PROGRESS TO A USER GOAL
# ==========================================

def find_matching_goal(user, subject, status_event=False):

    normalized_subject = normalize_text(subject)

    if not normalized_subject:
        return None

    goals = list(
        list_goals(user)[:200]
        if status_event
        else list_goals(user, status="active")[:200]
    )

    exact_matches = [
        goal
        for goal in goals
        if goal.normalized_title == normalized_subject
    ]

    if len(exact_matches) == 1:
        return exact_matches[0]

    # Status changes require an exact goal title.

    if status_event:
        return None

    subject_keywords = extract_keywords(subject)

    ignored_words = {
        "learn",
        "learning",
        "start",
        "build",
        "improve",
        "achieve",
        "become",
        "goal",
        "project",
        "lesson",
        "first",
    }

    subject_keywords -= ignored_words

    if not subject_keywords:
        return None

    scored = []

    for goal in goals:

        goal_keywords = (
            extract_keywords(goal.title)
            - ignored_words
        )

        if not goal_keywords:
            continue

        overlap = subject_keywords.intersection(
            goal_keywords
        )

        if not overlap:
            continue

        score = len(overlap) / len(goal_keywords)

        if score >= 0.5:
            scored.append((score, goal))

    scored.sort(
        key=lambda item: item[0],
        reverse=True,
    )

    if not scored:
        return None

    # Never guess between equally relevant goals.

    if (
        len(scored) > 1
        and scored[0][0] == scored[1][0]
    ):
        return None

    return scored[0][1]


# ==========================================
# PROCESS PROGRESS EVENTS
# ==========================================

@transaction.atomic
def recognize_progress_from_message(user, message):

    events = extract_progress_events(message)

    results = []

    for event in events:

        goal = find_matching_goal(
            user,
            event["subject"],
            status_event=event["type"] == "status",
        )

        if goal is None:
            continue

        if event["type"] == "status":

            requested_status = event["status"]

            allowed_transitions = {
                "active": {
                    "paused",
                    "completed",
                    "abandoned",
                },
                "paused": {
                    "active",
                    "completed",
                    "abandoned",
                },
                "completed": set(),
                "abandoned": {"active"},
            }

            if requested_status not in (
                allowed_transitions.get(goal.status, set())
            ):
                continue

            goal = update_goal_status(
                user,
                goal.pk,
                requested_status,
            )

            results.append({
                "goal_id": goal.pk,
                "title": goal.title,
                "type": "status",
                "status": goal.status,
            })

            continue

        try:

            progress = add_goal_progress(
                user,
                goal.pk,
                event["content"],
            )

        except ValueError:
            continue

        results.append({
            "goal_id": goal.pk,
            "title": goal.title,
            "type": event["type"],
            "progress_id": progress.pk,
            "content": progress.content,
        })

    return results
