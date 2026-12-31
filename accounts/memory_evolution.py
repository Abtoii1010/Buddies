import re

from .memory_engine import (
    normalize_text,
    clean_memory_content,
    is_sensitive,
)


MAX_EVOLUTION_LENGTH = 250


FORGET_PATTERNS = (
    r"^forget that (.+)$",
    r"^forget about (.+)$",
    r"^stop remembering that (.+)$",
    r"^remove the memory that (.+)$",
)


CHANGE_PATTERNS = (
    (
        "interest",
        r"^i no longer like (.+)$",
        "I like ",
    ),
    (
        "interest",
        r"^i don't like (.+) anymore$",
        "I like ",
    ),
    (
        "interest",
        r"^i no longer enjoy (.+)$",
        "I enjoy ",
    ),
    (
        "interest",
        r"^i don't enjoy (.+) anymore$",
        "I enjoy ",
    ),
)


REPLACEMENT_PATTERNS = (
    (
        "preference",
        r"^i used to prefer (.+?),? but (?:now )?i prefer (.+)$",
        "I prefer ",
    ),
    (
        "interest",
        r"^i used to like (.+?),? but (?:now )?i like (.+)$",
        "I like ",
    ),
    (
        "personal",
        r"^i used to live in (.+?),? but now i live in (.+)$",
        "I live in ",
    ),
)


UNCERTAINTY_PATTERN = re.compile(
    r"\b(?:maybe|perhaps|might|hypothetically|"
    r"pretend|just kidding|for example|not sure)\b",
    re.IGNORECASE,
)


def can_process_evolution(message):

    if not isinstance(message, str):
        return False

    message = message.strip()

    if not message or len(message) > 1000:
        return False

    if is_sensitive(message):
        return False

    if any(
        character in message
        for character in ('?', '"', chr(8220), chr(8221))
    ):
        return False

    if UNCERTAINTY_PATTERN.search(message):
        return False

    normalized = normalize_text(message)

    privacy_requests = (
        "don't remember",
        "do not remember",
        "don't save",
        "do not save",
        "don't store",
        "do not store",
        "keep this private",
        "don't track",
        "do not track",
        "don't record",
        "do not record",
    )

    if any(
        phrase in normalized
        for phrase in privacy_requests
    ):
        return False

    return True


def valid_evolution_content(content):

    if not isinstance(content, str):
        return False

    content = clean_memory_content(content)

    return (
        3 <= len(content) <= MAX_EVOLUTION_LENGTH
        and not is_sensitive(content)
    )


def extract_memory_evolution(message):

    if not can_process_evolution(message):
        return None

    text = clean_memory_content(message)

    if re.search(r"[.!;\n]", text):
        return None

    normalized = normalize_text(text)

    for pattern in FORGET_PATTERNS:

        match = re.fullmatch(
            pattern,
            normalized,
            re.IGNORECASE,
        )

        if not match:
            continue

        target = clean_memory_content(match.group(1))

        if not valid_evolution_content(target):
            return None

        return {
            "action": "forget",
            "memory_type": None,
            "old_content": target,
            "new_content": None,
        }

    for memory_type, pattern, prefix in REPLACEMENT_PATTERNS:

        match = re.fullmatch(
            pattern,
            text,
            re.IGNORECASE,
        )

        if not match:
            continue

        old_content = prefix + clean_memory_content(
            match.group(1)
        )

        new_content = prefix + clean_memory_content(
            match.group(2)
        )

        if not all(
            valid_evolution_content(content)
            for content in (old_content, new_content)
        ):
            return None

        if normalize_text(old_content) == normalize_text(new_content):
            return None

        return {
            "action": "replace",
            "memory_type": memory_type,
            "old_content": old_content,
            "new_content": new_content,
        }

    for memory_type, pattern, prefix in CHANGE_PATTERNS:

        match = re.fullmatch(
            pattern,
            normalized,
            re.IGNORECASE,
        )

        if not match:
            continue

        old_content = prefix + clean_memory_content(
            match.group(1)
        )

        if not valid_evolution_content(old_content):
            return None

        return {
            "action": "invalidate",
            "memory_type": memory_type,
            "old_content": old_content,
            "new_content": None,
        }

    return None
