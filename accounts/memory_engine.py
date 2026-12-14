import re

from .models import CompanionMemory


# ==========================================
# PRIVACY PROTECTION
# ==========================================

SENSITIVE_WORDS = [
    "password",
    "bank account",
    "account number",
    "credit card",
    "debit card",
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
    "self harm",
    "suicide",
]


def normalize_text(text):
    return " ".join(text.lower().split())


def is_sensitive(text):
    normalized = normalize_text(text)

    for word in SENSITIVE_WORDS:
        pattern = r"\b" + re.escape(word) + r"\b"

        if re.search(pattern, normalized):
            return True

    return False


# ==========================================
# SAVE MEMORY
# ==========================================

def save_memory(user, memory_type, content):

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
        memory_type=memory_type,
    )

    for memory in existing_memories:

        if normalize_text(memory.content) == normalize_text(content):
            return memory

    return CompanionMemory.objects.create(
        user=user,
        memory_type=memory_type,
        content=content,
    )


# ==========================================
# EXTRACT MEMORIES
# ==========================================

def extract_memories_from_message(user, message):

    if not message:
        return []

    text = message.strip()

    if not text or is_sensitive(text):
        return []

    patterns = [
        (
            "goal",
            r"(?:my goal is|i want to become|i'm working towards|i am working towards)\s+(.+)",
        ),
        (
            "interest",
            r"(?:i enjoy|i love|i'm interested in|i am interested in)\s+(.+)",
        ),
        (
            "preference",
            r"(?:i prefer|i like)\s+(.+)",
        ),
    ]

    extracted_memories = []

    for memory_type, pattern in patterns:

        match = re.search(pattern, text, re.IGNORECASE)

        if not match:
            continue

        content = match.group(1).strip(" .!?")

        if len(content) < 3 or len(content) > 150:
            continue

        memory = save_memory(
            user=user,
            memory_type=memory_type,
            content=content,
        )

        if memory:
            extracted_memories.append(memory)

        break

    return extracted_memories


# ==========================================
# RETRIEVE RELEVANT MEMORIES
# ==========================================

def get_relevant_memories(user, query=None, limit=5):

    limit = max(1, min(int(limit), 20))

    memories = CompanionMemory.objects.filter(
        user=user
    ).order_by("-updated_at")

    if not query:
        return list(memories[:limit])

    query_words = set(
        re.findall(r"\b\w+\b", query.lower())
    )

    if not query_words:
        return []

    scored_memories = []

    for memory in memories:

        memory_words = set(
            re.findall(r"\b\w+\b", memory.content.lower())
        )

        score = len(query_words.intersection(memory_words))

        if score > 0:
            scored_memories.append((score, memory))

    scored_memories.sort(
        key=lambda item: (
            item[0],
            item[1].updated_at,
        ),
        reverse=True,
    )

    return [
        memory
        for score, memory in scored_memories[:limit]
    ]


# ==========================================
# LIST USER MEMORIES
# ==========================================

def list_memories(user):

    return CompanionMemory.objects.filter(
        user=user
    ).order_by("-updated_at")


# ==========================================
# DELETE ONE MEMORY
# ==========================================

def delete_memory(user, memory_id):

    deleted, _ = CompanionMemory.objects.filter(
        user=user,
        id=memory_id,
    ).delete()

    return deleted > 0


# ==========================================
# CLEAR ALL USER MEMORIES
# ==========================================

def clear_memories(user):

    deleted, _ = CompanionMemory.objects.filter(
        user=user
    ).delete()

    return deleted