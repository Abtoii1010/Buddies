import re

from .models import CompanionMemory


# Information we should never automatically save
SENSITIVE_WORDS = [
    "password",
    "bank account",
    "account number",
    "home address",
    "phone number",
    "medical",
    "diagnosis",
    "illness",
    "medication",
    "religion",
    "muslim",
    "christian",
    "politics",
    "political",
    "sexuality",
    "ethnicity",
    "race",
]


def normalize_text(text):
    """Normalize text to help identify duplicate memories."""
    return " ".join(text.lower().split())


def is_sensitive(text):
    """Prevent automatic storage of sensitive information."""
    text = text.lower()

    return any(
        word in text for word in SENSITIVE_WORDS
    )


def save_memory(user, memory_type, content):
    """Save a memory while avoiding duplicates."""

    allowed_types = [
        "interest",
        "goal",
        "personal",
        "situation",
        "preference",
    ]

    content = " ".join(content.split()).strip()

    if not content:
        return None

    if memory_type not in allowed_types:
        return None

    if len(content) > 250:
        return None

    if is_sensitive(content):
        return None

    existing_memories = CompanionMemory.objects.filter(
        user=user,
        memory_type=memory_type
    )

    for memory in existing_memories:
        if normalize_text(memory.content) == normalize_text(content):
            return memory

    return CompanionMemory.objects.create(
        user=user,
        memory_type=memory_type,
        content=content
    )


def extract_memories_from_message(user, message):
    """
    Extract simple, useful information from a message.

    Only recognizes interests, goals and preferences.
    """

    text = message.strip()

    if not text or is_sensitive(text):
        return []

    memories = []

    patterns = [
        (
            "goal",
            r"(?:my goal is|i want to become|i'm working towards|i am working towards)\s+(.+)"
        ),
        (
            "interest",
            r"(?:i enjoy|i love|i'm interested in|i am interested in)\s+(.+)"
        ),
        (
            "preference",
            r"(?:i prefer|i like)\s+(.+)"
        ),
    ]

    for memory_type, pattern in patterns:

        match = re.search(pattern, text, re.IGNORECASE)

        if match:
            content = match.group(1).strip(" .!?")

            # Avoid saving very short or excessively long content
            if len(content) < 3 or len(content) > 150:
                continue

            memory = save_memory(
                user,
                memory_type,
                content
            )

            if memory:
                memories.append(memory)

            break

    return memories


def get_relevant_memories(user, query=None, limit=8):
    """Retrieve memories relevant to a conversation."""

    memories = CompanionMemory.objects.filter(
        user=user
    ).order_by("-updated_at")

    if not query:
        return list(memories[:limit])

    query_words = set(
        re.findall(r"\b\w+\b", query.lower())
    )

    scored_memories = []

    for memory in memories:

        memory_words = set(
            re.findall(r"\b\w+\b", memory.content.lower())
        )

        score = len(query_words.intersection(memory_words))

        if score > 0:
            scored_memories.append((score, memory))

    scored_memories.sort(
        key=lambda item: item[0],
        reverse=True
    )

    return [
        memory for score, memory in scored_memories[:limit]
    ]


def list_memories(user):
    """Get all memories belonging to a user."""

    return CompanionMemory.objects.filter(
        user=user
    ).order_by("-updated_at")


def delete_memory(user, memory_id):
    """Delete a memory belonging to the requesting user."""

    deleted, _ = CompanionMemory.objects.filter(
        user=user,
        id=memory_id
    ).delete()

    return deleted > 0