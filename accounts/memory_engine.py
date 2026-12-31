import re
import unicodedata

from django.utils import timezone

from .models import CompanionMemory


# ==========================================
# MEMORY CONFIGURATION
# ==========================================

ALLOWED_MEMORY_TYPES = {
    "interest",
    "goal",
    "personal",
    "situation",
    "preference",
}

MAX_MEMORY_LENGTH = 250

MAX_MEMORIES_PER_MESSAGE = 5

MAX_RETRIEVAL_LIMIT = 20

MAX_RETRIEVAL_CANDIDATES = 500


# ==========================================
# PRIVACY PROTECTION
# ==========================================

SENSITIVE_WORDS = [
    "password",
    "passcode",
    "secret key",
    "api key",
    "private key",
    "authentication code",
    "verification code",
    "otp",
    "pin number",
    "bank account",
    "account number",
    "credit card",
    "debit card",
    "card number",
    "bvn",
    "nin",
    "national identification number",
    "social security number",
    "passport number",
    "home address",
    "street address",
    "phone number",
    "medical",
    "diagnosis",
    "illness",
    "medication",
    "mental illness",
    "depression",
    "anxiety disorder",
    "hiv",
    "diabetes",
    "religion",
    "muslim",
    "christian",
    "politics",
    "political",
    "sexuality",
    "sexual orientation",
    "ethnicity",
    "race",
    "self harm",
    "self-harm",
    "suicide",
    "criminal record",
    "trade union",
]


SENSITIVE_PATTERNS = [
    re.compile(
        r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",
        re.IGNORECASE,
    ),

    re.compile(
        r"(?<!\w)\+?\d(?:[\s().-]*\d){9,}(?!\w)"
    ),

    re.compile(
        r"\b(?:password|passcode|secret|token|pin)"
        r"\s*(?:is|=|:)\s*\S+",
        re.IGNORECASE,
    ),

    re.compile(
        r"\b\d{1,6}\s+[A-Za-z\s]{2,40}"
        r"\b(?:street|road|avenue|lane|drive|close)\b",
        re.IGNORECASE,
    ),
]


# ==========================================
# COMMON WORDS
# ==========================================

STOP_WORDS = {
    "a", "an", "the", "i", "me", "my",
    "mine", "you", "your", "yours",
    "he", "she", "it", "we", "they",
    "is", "am", "are", "was", "were",
    "be", "been", "being", "to", "of",
    "in", "on", "at", "for", "from",
    "with", "and", "or", "but", "as",
    "this", "that", "these", "those",
    "do", "does", "did", "can", "could",
    "would", "should", "will", "have",
    "has", "had", "what", "which", "who",
    "when", "where", "why", "how",
    "about", "tell", "please", "really",
    "very", "just", "some", "want",
    "like", "love", "prefer",
}


# ==========================================
# MEMORY TYPE WEIGHTS
# ==========================================

MEMORY_TYPE_WEIGHTS = {
    "goal": 1.3,
    "preference": 1.2,
    "interest": 1.1,
    "personal": 1.0,
    "situation": 0.8,
}


# ==========================================
# MEMORY EXTRACTION PATTERNS
# ==========================================

MEMORY_PATTERNS = [

    (
        "goal",
        r"^(?:my goal is|my dream is|my ambition is)"
        r"\s+(.+)$",
    ),

    (
        "goal",
        r"^(?:i want to become|i hope to become|"
        r"i plan to become)\s+(.+)$",
    ),

    (
        "goal",
        r"^(?:i am working towards|i'm working towards|"
        r"i am trying to learn|i'm trying to learn)"
        r"\s+(.+)$",
    ),

    (
        "goal",
        r"^(?:i want to learn|i plan to learn|"
        r"i am learning|i'm learning)\s+(.+)$",
    ),

    (
        "interest",
        r"^(?:i enjoy|i love|i am interested in|"
        r"i'm interested in)\s+(.+)$",
    ),

    (
        "interest",
        r"^(?:my hobby is|my hobbies are|"
        r"i am passionate about|i'm passionate about)"
        r"\s+(.+)$",
    ),

    (
        "preference",
        r"^(?:i prefer|i like)\s+(.+)$",
    ),

    (
        "preference",
        r"^(my favou?rite\s+.{1,50}?\s+"
        r"(?:is|are)\s+.+)$",
    ),

    (
        "preference",
        r"^(?:i usually prefer|i would rather)"
        r"\s+(.+)$",
    ),

    (
        "personal",
        r"^(?:i work as|i am studying|i'm studying)"
        r"\s+(.+)$",
    ),

    (
        "personal",
        r"^(?:my profession is|my occupation is)"
        r"\s+(.+)$",
    ),
]


# ==========================================
# TEXT NORMALIZATION
# ==========================================

def normalize_text(text):

    if not isinstance(text, str):
        return ""

    text = unicodedata.normalize(
        "NFKC",
        text,
    )

    text = text.replace("’", "'")

    return " ".join(
        text.casefold().split()
    )


# ==========================================
# CHECK SENSITIVE INFORMATION
# ==========================================

def is_sensitive(text):

    normalized = normalize_text(text)

    if not normalized:
        return False

    for word in SENSITIVE_WORDS:

        pattern = (
            r"\b"
            + re.escape(word)
            + r"\b"
        )

        if re.search(pattern, normalized):
            return True

    for pattern in SENSITIVE_PATTERNS:

        if pattern.search(normalized):
            return True

    return False


# ==========================================
# CLEAN MEMORY CONTENT
# ==========================================

def clean_memory_content(content):

    if not isinstance(content, str):
        return ""

    content = unicodedata.normalize(
        "NFKC",
        content,
    )

    content = " ".join(
        content.split()
    )

    return content.strip(" .!?")


# ==========================================
# EXTRACT MEANINGFUL WORDS
# ==========================================

def extract_keywords(text):

    normalized = normalize_text(text)

    words = re.findall(
        r"\b\w+\b",
        normalized,
    )

    return {
        word
        for word in words
        if len(word) > 1
        and word not in STOP_WORDS
    }


# ==========================================
# SAVE MEMORY
# ==========================================

def save_memory(user, memory_type, content):

    if memory_type not in ALLOWED_MEMORY_TYPES:
        return None

    content = clean_memory_content(content)

    if not content:
        return None

    if len(content) > MAX_MEMORY_LENGTH:
        return None

    if is_sensitive(content):
        return None

    normalized_content = normalize_text(
        content
    )

    existing_memories = (
        CompanionMemory.objects.filter(
            user=user,
            memory_type=memory_type,
        )
    )

    # Prevent normalized duplicate memories.

    for memory in existing_memories.iterator():

        if (
            normalize_text(memory.content)
            == normalized_content
        ):

            memory.save(
                update_fields=["updated_at"]
            )

            return memory

    return CompanionMemory.objects.create(
        user=user,
        memory_type=memory_type,
        content=content,
    )


# ==========================================
# SPLIT USER MESSAGE
# ==========================================

def split_memory_statements(message):

    if not isinstance(message, str):
        return []

    message = message.replace("’", "'")

    statements = re.split(
        r"[.!?;\n]+"
        r"|\s+and\s+(?=(?:i|my)\s)",
        message,
        flags=re.IGNORECASE,
    )

    return [
        statement.strip()
        for statement in statements
        if statement.strip()
    ]


# ==========================================
# EXTRACT MEMORIES FROM MESSAGE
# ==========================================

def extract_memories_from_message(
    user,
    message,
):

    if not isinstance(message, str):
        return []

    message = message.strip()

    if not message:
        return []

    # Avoid automatic storage when the message
    # contains recognizable sensitive information.

    if is_sensitive(message):
        return []

    normalized_message = normalize_text(
        message
    )

    # Do not automatically save information
    # when the user requests that it not be remembered.

    privacy_requests = (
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

    if any(
        phrase in normalized_message
        for phrase in privacy_requests
    ):
        return []

    extracted_memories = []

    statements = split_memory_statements(
        message
    )

    seen = set()

    for statement in statements:

        if (
            len(extracted_memories)
            >= MAX_MEMORIES_PER_MESSAGE
        ):
            break

        for memory_type, pattern in MEMORY_PATTERNS:

            match = re.search(
                pattern,
                statement,
                re.IGNORECASE,
            )

            if not match:
                continue

            content = clean_memory_content(
                match.group(1)
            )

            if len(content) < 3:
                continue

            if len(content) > 150:
                continue

            if is_sensitive(content):
                continue

            # Preserve the complete statement so
            # memories retain their original meaning.

            memory_content = clean_memory_content(
                statement
            )

            if len(memory_content) > MAX_MEMORY_LENGTH:
                continue

            memory_key = (
                memory_type,
                normalize_text(memory_content),
            )

            if memory_key in seen:
                break

            memory = save_memory(
                user=user,
                memory_type=memory_type,
                content=memory_content,
            )

            if memory:

                extracted_memories.append(
                    memory
                )

                seen.add(memory_key)

            break

    return extracted_memories


# ==========================================
# CALCULATE RECENCY SCORE
# ==========================================

def calculate_recency_score(memory):

    updated_at = memory.updated_at

    if not updated_at:
        return 0.0

    age = timezone.now() - updated_at

    age_days = max(
        0,
        age.total_seconds() / 86400,
    )

    return 1.0 / (
        1.0 + age_days / 30.0
    )


# ==========================================
# CALCULATE MEMORY RELEVANCE
# ==========================================

def calculate_memory_score(
    memory,
    query,
):

    query_keywords = extract_keywords(
        query
    )

    memory_keywords = extract_keywords(
        memory.content
    )

    if not query_keywords:
        return 0.0

    if not memory_keywords:
        return 0.0

    matching_keywords = (
        query_keywords.intersection(
            memory_keywords
        )
    )

    if not matching_keywords:
        return 0.0

    # Keyword relevance.

    keyword_score = (
        len(matching_keywords) * 3.0
    )

    # Proportion of the query that matches.

    coverage_score = (
        len(matching_keywords)
        / len(query_keywords)
    ) * 2.0

    # Memory category importance.

    type_weight = MEMORY_TYPE_WEIGHTS.get(
        memory.memory_type,
        1.0,
    )

    # Prefer newer memories when relevance
    # scores are otherwise similar.

    recency_score = calculate_recency_score(
        memory
    )

    score = (
        (keyword_score + coverage_score)
        * type_weight
        + recency_score
    )

    return round(score, 4)


# ==========================================
# DETECT MEMORY RECALL QUESTIONS
# ==========================================

def is_memory_recall_query(query):

    normalized = normalize_text(query)

    recall_patterns = [
        r"\bwhat do you remember about me\b",
        r"\bwhat do you know about me\b",
        r"\bwhat have i told you\b",
        r"\bwhat do you remember\b",
        r"\bwhat are my interests\b",
        r"\bwhat are my preferences\b",
        r"\bwhat are my goals\b",
        r"\bwhat is my goal\b",
        r"\bwhat is my hobby\b",
        r"\bwhat are my hobbies\b",
    ]

    return any(
        re.search(pattern, normalized)
        for pattern in recall_patterns
    )


# ==========================================
# DETECT REQUESTED MEMORY CATEGORY
# ==========================================

def get_requested_memory_type(query):

    normalized = normalize_text(query)

    category_patterns = {

        "goal": (
            r"\b(?:goal|goals|ambition|ambitions)\b"
        ),

        "interest": (
            r"\b(?:interest|interests|hobby|hobbies)\b"
        ),

        "preference": (
            r"\b(?:preference|preferences|"
            r"favourite|favorite)\b"
        ),
    }

    for memory_type, pattern in category_patterns.items():

        if re.search(pattern, normalized):
            return memory_type

    return None


# ==========================================
# RETRIEVE RELEVANT MEMORIES
# ==========================================

def get_relevant_memories(
    user,
    query=None,
    limit=5,
):

    limit = max(
        0,
        min(
            int(limit),
            MAX_RETRIEVAL_LIMIT,
        ),
    )

    if limit == 0:
        return []

    memories = CompanionMemory.objects.filter(
        user=user
    ).order_by(
        "-updated_at",
        "-id",
    )

    # General memory retrieval.

    if not query:

        results = []

        for memory in memories.iterator():

            if is_sensitive(memory.content):
                continue

            results.append(memory)

            if len(results) >= limit:
                break

        return results

    # Explicit memory recall.

    if is_memory_recall_query(query):

        requested_type = (
            get_requested_memory_type(query)
        )

        if requested_type:

            memories = memories.filter(
                memory_type=requested_type
            )

        results = []

        for memory in memories.iterator():

            if is_sensitive(memory.content):
                continue

            results.append(memory)

            if len(results) >= limit:
                break

        return results

    # Weighted relevance retrieval.

    scored_memories = []

    for memory in memories[
        :MAX_RETRIEVAL_CANDIDATES
    ]:

        if is_sensitive(memory.content):
            continue

        score = calculate_memory_score(
            memory,
            query,
        )

        if score > 0:

            scored_memories.append(
                (score, memory)
            )

    scored_memories.sort(
        key=lambda item: (
            item[0],
            item[1].updated_at,
            item[1].id,
        ),
        reverse=True,
    )

    return [
        memory
        for score, memory
        in scored_memories[:limit]
    ]


# ==========================================
# LIST USER MEMORIES
# ==========================================

def list_memories(user):

    return CompanionMemory.objects.filter(
        user=user
    ).order_by(
        "-updated_at",
        "-id",
    )


# ==========================================
# DELETE ONE MEMORY
# ==========================================

def delete_memory(user, memory_id):

    deleted, _ = (
        CompanionMemory.objects.filter(
            user=user,
            id=memory_id,
        ).delete()
    )

    return deleted > 0


# ==========================================
# CLEAR ALL USER MEMORIES
# ==========================================

def clear_memories(user):

    deleted, _ = (
        CompanionMemory.objects.filter(
            user=user
        ).delete()
    )

    return deleted


# ==========================================
# MEMORY STATISTICS
# ==========================================

def get_memory_statistics(user):

    memories = CompanionMemory.objects.filter(
        user=user
    )

    return {
        "total": memories.count(),

        "interests": memories.filter(
            memory_type="interest"
        ).count(),

        "goals": memories.filter(
            memory_type="goal"
        ).count(),

        "preferences": memories.filter(
            memory_type="preference"
        ).count(),

        "personal": memories.filter(
            memory_type="personal"
        ).count(),

        "situations": memories.filter(
            memory_type="situation"
        ).count(),
    }



# BUDDIES LEGACY GOAL MEMORY ALIGNMENT

from functools import wraps as _goal_memory_wraps


_original_save_memory = save_memory
_original_extract_memories = extract_memories_from_message
_original_get_relevant_memories = get_relevant_memories


def _legacy_memory_type(memory):

    if isinstance(memory, dict):
        return memory.get(
            "memory_type",
            memory.get("type", ""),
        )

    return getattr(memory, "memory_type", "")


@_goal_memory_wraps(_original_save_memory)
def save_memory(*args, **kwargs):

    import inspect

    bound = inspect.signature(
        _original_save_memory
    ).bind(*args, **kwargs)

    bound.apply_defaults()

    memory_type = bound.arguments.get("memory_type")

    if memory_type == "goal":
        return None

    return _original_save_memory(*args, **kwargs)


@_goal_memory_wraps(_original_extract_memories)
def extract_memories_from_message(*args, **kwargs):

    memories = _original_extract_memories(
        *args,
        **kwargs,
    )

    return [
        memory
        for memory in memories
        if _legacy_memory_type(memory) != "goal"
    ]


@_goal_memory_wraps(_original_get_relevant_memories)
def get_relevant_memories(*args, **kwargs):

    memories = _original_get_relevant_memories(
        *args,
        **kwargs,
    )

    return [
        memory
        for memory in memories
        if _legacy_memory_type(memory) != "goal"
    ]
