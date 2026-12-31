import re

from .goal_engine import (
    create_goal,
    validate_goal_content,
    MAX_GOAL_LENGTH,
)

from .memory_engine import (
    normalize_text,
    clean_memory_content,
    is_sensitive,
    split_memory_statements,
)


MAX_GOALS_PER_MESSAGE = 3


PRIVACY_REQUESTS = (
    "don't remember",
    "do not remember",
    "don't save",
    "do not save",
    "forget this",
    "don't store",
    "do not store",
    "keep this private",
    "don't track",
    "do not track",
    "don't record",
    "do not record",
)


GOAL_PATTERNS = (

    (
        r"^(?:my goal is to|my dream is to|"
        r"my ambition is to)\s+(.+)$",
        "",
    ),

    (
        r"^(?:i want to learn|i plan to learn|"
        r"i am learning|i'm learning|"
        r"i am trying to learn|i'm trying to learn)"
        r"\s+(.+)$",
        "Learn ",
    ),

    (
        r"^(?:i want to become|i plan to become|"
        r"i hope to become)\s+(.+)$",
        "Become ",
    ),

    (
        r"^(?:i want to start|i plan to start)"
        r"\s+(.+)$",
        "Start ",
    ),

    (
        r"^(?:i want to build|i plan to build)"
        r"\s+(.+)$",
        "Build ",
    ),

    (
        r"^(?:i want to improve|i plan to improve)"
        r"\s+(.+)$",
        "Improve ",
    ),

    (
        r"^(?:i want to achieve|i plan to achieve)"
        r"\s+(.+)$",
        "Achieve ",
    ),

)


UNCERTAIN_PATTERNS = (
    r"\bmaybe\b",
    r"\bsomeday\b",
    r"\bnot sure\b",
    r"\bjust kidding\b",
    r"\bjust joking\b",
    r"\bfor example\b",
    r"\bpretend\b",
    r"\bhypothetically\b",
    r"\bif\b",
    r"\bno longer\b",
    r"\bnot anymore\b",
    r"\bused to\b",
    r"\bbut\b",
    r"\bnot\b",
)


# ==========================================
# MESSAGE PRIVACY
# ==========================================

def can_process_goal_message(message):

    if not isinstance(message, str):
        return False

    if not message.strip():
        return False

    if len(message) > 10000:
        return False

    if is_sensitive(message):
        return False

    normalized = normalize_text(message)

    if any(
        phrase in normalized
        for phrase in PRIVACY_REQUESTS
    ):
        return False

    return True


# ==========================================
# GOAL TITLE FORMATTING
# ==========================================

def format_goal_title(title):

    title = clean_memory_content(title)

    if not title:
        return ""

    return title[0].upper() + title[1:]


# ==========================================
# UNCERTAIN GOAL DETECTION
# ==========================================

def is_uncertain_goal(statement):

    normalized = normalize_text(statement)

    return any(
        re.search(pattern, normalized)
        for pattern in UNCERTAIN_PATTERNS
    )


# ==========================================
# EXTRACT GOAL CANDIDATES
# ==========================================

def extract_goal_candidates(message):

    if not can_process_goal_message(message):
        return []

    # Avoid interpreting questions, quotations,
    # examples or hypothetical messages as goals.

    if any(char in message for char in ('?', '"', '?', '?')):
        return []

    if is_uncertain_goal(message):
        return []

    statements = split_memory_statements(message)

    candidates = []
    seen = set()

    for statement in statements:

        if len(candidates) >= MAX_GOALS_PER_MESSAGE:
            break

        if is_uncertain_goal(statement):
            continue

        for pattern, prefix in GOAL_PATTERNS:

            match = re.fullmatch(
                pattern,
                statement,
                flags=re.IGNORECASE,
            )

            if not match:
                continue

            content = clean_memory_content(
                match.group(1)
            )

            if len(content) < 3:
                break

            title = format_goal_title(
                prefix + content
            )

            try:

                title = validate_goal_content(
                    title,
                    MAX_GOAL_LENGTH,
                )

            except ValueError:
                break

            normalized_title = normalize_text(title)

            if normalized_title in seen:
                break

            candidates.append(title)
            seen.add(normalized_title)

            break

    return candidates


# ==========================================
# SAVE RECOGNIZED GOALS
# ==========================================

def recognize_goals_from_message(
    user,
    message,
    companion_type="",
):

    candidates = extract_goal_candidates(message)

    recognized = []

    for title in candidates:

        goal, created = create_goal(

            user=user,

            title=title,

            companion_type=companion_type,
        )

        recognized.append({

            "goal_id": goal.pk,

            "title": goal.title,

            "status": goal.status,

            "created": created,
        })

    return recognized
