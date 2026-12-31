import logging

from django.db import transaction

from .goal_recognition import (
    can_process_goal_message,
    recognize_goals_from_message,
)

from .goal_progress_engine import (
    recognize_progress_from_message,
)

from .continuity_engine import (
    build_continuity_context,
    build_continuity_instructions,
    format_continuity_context,
    should_suppress_followup,
)


logger = logging.getLogger(__name__)


def empty_goal_result():

    return {
        "recognized_goals": [],
        "progress_events": [],
    }


# ==========================================
# PROCESS USER GOAL ACTIVITY
# ==========================================

@transaction.atomic
def process_goal_activity(
    user,
    message,
    companion_type,
):

    # BUDDIES GOAL PRIVACY ENFORCEMENT

    from .goal_preferences import is_goal_tracking_enabled

    if not is_goal_tracking_enabled(user):
        return empty_goal_result()

    if not can_process_goal_message(message):
        return empty_goal_result()

    if should_suppress_followup(message):
        return empty_goal_result()

    recognized_goals = recognize_goals_from_message(
        user=user,
        message=message,
        companion_type=companion_type,
    )

    progress_events = recognize_progress_from_message(
        user=user,
        message=message,
    )

    return {
        "recognized_goals": recognized_goals,
        "progress_events": progress_events,
    }


# ==========================================
# SAFE GOAL ACTIVITY PROCESSING
# ==========================================

def safely_process_goal_activity(
    user,
    message,
    companion_type,
):

    try:

        return process_goal_activity(
            user=user,
            message=message,
            companion_type=companion_type,
        )

    except Exception:

        logger.warning(
            "Buddies goal activity processing failed.",
            exc_info=True,
        )

        return empty_goal_result()


# ==========================================
# PREPARE GOAL INTELLIGENCE
# ==========================================

def prepare_goal_intelligence(
    user,
    message,
    companion_type,
    plan="free",
):

    instructions = build_continuity_instructions(
        companion_type=companion_type,
        plan=plan,
    )

    try:

        from .goal_preferences import are_goal_followups_enabled

        if not are_goal_followups_enabled(user):

            return {
                "instructions": (
                    "Do not initiate follow-ups based on saved goals. "
                    "Respond normally to the user's current request."
                ),
                "context": "",
                "goals_used": 0,
            }

        context = build_continuity_context(
            user=user,
            latest_message=message,
            plan=plan,
        )

        formatted_context = format_continuity_context(
            context
        )

        return {
            "instructions": instructions,
            "context": formatted_context,
            "goals_used": len(
                context["relevant_goals"]
            ),
        }

    except Exception:

        logger.warning(
            "Buddies goal context preparation failed.",
            exc_info=True,
        )

        return {
            "instructions": instructions,
            "context": "",
            "goals_used": 0,
        }
