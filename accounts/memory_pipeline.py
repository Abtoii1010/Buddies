import logging

from .memory_engine import (
    extract_memories_from_message,
)

from .memory_evolution_integration import (
    safely_apply_memory_evolution,
    should_skip_memory_extraction,
)


logger = logging.getLogger(__name__)


def build_memory_acknowledgement(result):

    status = result.get("status")
    action = result.get("action")

    if status == "failed":

        return (
            "I couldn't verify the saved memory update. "
            "Please try again or manage your saved memories "
            "in Settings."
        )

    if not result.get("recognized"):
        return None

    if status == "applied":

        if action == "forget":

            return (
                "I've removed the matching saved memory. "
                "Your original chat messages have not "
                "been deleted."
            )

        if action == "invalidate":

            return (
                "Thanks for telling me. I've removed "
                "the outdated saved memory."
            )

        if action == "replace":

            return (
                "Thanks for the update. I've replaced "
                "the old saved memory with your "
                "current information."
            )

    if status == "not_found":

        if action == "forget":

            return (
                "I couldn't find an exact matching saved "
                "memory. You can check your saved memories "
                "in Settings or tell me exactly which "
                "memory you want removed."
            )

        return (
            "I understand that things have changed. "
            "I couldn't find an exact matching saved "
            "memory to update."
        )

    return (
        "I couldn't complete the saved memory change. "
        "You can manage your saved memories in Settings."
    )


def process_message_memory(user, message):

    result = {
        "evolution": None,
        "acknowledgement": None,
        "memories_saved": 0,
        "extraction_failed": False,
    }

    if (
        not user
        or not user.is_authenticated
        or not user.pk
        or not isinstance(message, str)
        or not message.strip()
    ):
        return result

    evolution = safely_apply_memory_evolution(
        user=user,
        message=message,
    )

    result["evolution"] = evolution

    if should_skip_memory_extraction(evolution):

        result["acknowledgement"] = (
            build_memory_acknowledgement(evolution)
        )

        return result

    try:

        memories = extract_memories_from_message(
            user,
            message,
        )

        result["memories_saved"] = len(memories or [])

    except Exception:

        logger.warning(
            "Message memory extraction failed."
        )

        result["extraction_failed"] = True

    return result
