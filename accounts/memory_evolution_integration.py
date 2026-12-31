import logging

from .memory_evolution_storage import (
    apply_memory_evolution,
    evolution_result,
)


logger = logging.getLogger(__name__)


def safely_apply_memory_evolution(user, message):

    try:

        return apply_memory_evolution(
            user=user,
            message=message,
        )

    except Exception:

        logger.warning(
            "Memory evolution operation failed.",
            exc_info=True,
        )

        return evolution_result(
            status="failed",
        )


def build_memory_evolution_instructions(result):

    if not isinstance(result, dict):
        return ""

    if result.get("status") == "failed":

        return (
            "A saved-memory update could not be verified. "
            "Do not claim that any saved memory was "
            "updated or deleted."
        )

    if not result.get("recognized"):
        return ""

    action = result.get("action")
    status = result.get("status")

    if status == "applied":

        if action == "forget":

            return (
                "The user's matching saved memory has been "
                "removed. Acknowledge the request naturally "
                "without unnecessarily repeating the forgotten "
                "information. Do not claim that chat history "
                "or all copies of the information were deleted."
            )

        if action == "invalidate":

            return (
                "An outdated saved memory has been removed. "
                "Respect the user's current statement and "
                "do not rely on the outdated information."
            )

        if action == "replace":

            return (
                "The user's matching saved memory has been "
                "updated. Use the corrected information "
                "instead of the previous information."
            )

    if status == "not_found":

        if action == "forget":

            return (
                "No exact matching saved memory was found. "
                "Do not claim successful deletion. If needed, "
                "ask the user which saved memory they mean "
                "or direct them to memory management settings."
            )

        return (
            "The user has expressed a change in their "
            "circumstances or preferences. Respect their "
            "current statement, but do not claim that a "
            "saved memory was updated."
        )

    return (
        "A memory change was recognized but was not "
        "successfully applied. Do not claim successful "
        "memory modification."
    )


def should_skip_memory_extraction(result):

    if not isinstance(result, dict):
        return False

    return (
        result.get("recognized") is True
        or result.get("status") == "failed"
    )
