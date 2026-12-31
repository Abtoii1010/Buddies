from django.db import transaction

from .models import CompanionMemory

# BUDDIES HISTORICAL MEMORY PROTECTION
from .memory_history import exclude_matching_history


from .memory_engine import (
    normalize_text,
    save_memory,
)

from .memory_evolution import (
    extract_memory_evolution,
    valid_evolution_content,
)


EVOLVABLE_MEMORY_TYPES = (
    "interest",
    "preference",
    "personal",
    "situation",
)


def evolution_result(
    recognized=False,
    action=None,
    status="ignored",
    removed=0,
    replaced=0,
):

    return {
        "recognized": recognized,
        "action": action,
        "status": status,
        "removed": removed,
        "replaced": replaced,
    }


def find_matching_memories(
    user,
    content,
    memory_type=None,
):

    normalized = normalize_text(content)

    queryset = (
        CompanionMemory.objects
        .select_for_update()
        .filter(
            user=user,
            memory_type__in=EVOLVABLE_MEMORY_TYPES,
        )
        .order_by("id")
    )

    if memory_type is not None:
        queryset = queryset.filter(
            memory_type=memory_type
        )

    return [
        memory
        for memory in queryset
        if normalize_text(memory.content) == normalized
    ]


@transaction.atomic
def apply_memory_evolution(user, message):

    if (
        not user
        or not user.is_authenticated
        or not user.pk
    ):
        return evolution_result(
            status="unauthorized"
        )

    change = extract_memory_evolution(message)

    if not change:
        return evolution_result()

    action = change["action"]
    memory_type = change["memory_type"]
    old_content = change["old_content"]
    new_content = change["new_content"]

    if not valid_evolution_content(old_content):
        return evolution_result(
            recognized=True,
            action=action,
            status="invalid",
        )

    matches = find_matching_memories(
        user=user,
        content=old_content,
        memory_type=memory_type,
    )

    if not matches:
        return evolution_result(
            recognized=True,
            action=action,
            status="not_found",
        )

    if action in ("forget", "invalidate"):

        ids = [memory.pk for memory in matches]

        CompanionMemory.objects.filter(
            user=user,
            pk__in=ids,
        ).delete()

        exclude_matching_history(
            user=user,
            content=old_content,
        )

        return evolution_result(
            recognized=True,
            action=action,
            status="applied",
            removed=len(ids),
        )

    if action == "replace":

        if (
            memory_type not in EVOLVABLE_MEMORY_TYPES
            or not valid_evolution_content(new_content)
        ):
            return evolution_result(
                recognized=True,
                action=action,
                status="invalid",
            )

        replacement = save_memory(
            user=user,
            memory_type=memory_type,
            content=new_content,
        )

        if replacement is None:

            transaction.set_rollback(True)

            return evolution_result(
                recognized=True,
                action=action,
                status="replacement_failed",
            )

        ids = [
            memory.pk
            for memory in matches
            if memory.pk != replacement.pk
        ]

        CompanionMemory.objects.filter(
            user=user,
            pk__in=ids,
        ).delete()

        exclude_matching_history(
            user=user,
            content=old_content,
        )

        return evolution_result(
            recognized=True,
            action=action,
            status="applied",
            removed=len(ids),
            replaced=1,
        )

    return evolution_result(
        recognized=True,
        action=action,
        status="unsupported",
    )
