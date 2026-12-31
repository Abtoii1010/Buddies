from .models import Message

from .memory_engine import (
    normalize_text,
    clean_memory_content,
)


def exclude_matching_history(user, content):

    if (
        not user
        or not user.is_authenticated
        or not user.pk
        or not isinstance(content, str)
    ):
        return 0

    target = normalize_text(
        clean_memory_content(content)
    )

    if len(target) < 3:
        return 0

    messages = Message.objects.filter(
        conversation__user=user,
        excluded_from_ai_context=False,
    ).only("id", "content")

    matching_ids = []

    for message in messages.iterator(chunk_size=500):

        normalized = normalize_text(
            clean_memory_content(message.content)
        )

        if target in normalized:
            matching_ids.append(message.pk)

    if not matching_ids:
        return 0

    return Message.objects.filter(
        conversation__user=user,
        pk__in=matching_ids,
    ).update(
        excluded_from_ai_context=True
    )


def get_protected_history(conversation):

    return conversation.messages.filter(
        excluded_from_ai_context=False
    )
