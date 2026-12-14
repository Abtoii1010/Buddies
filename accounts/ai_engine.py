import anthropic

from django.conf import settings

from .models import Message
from .memory_engine import get_relevant_memories, is_sensitive


def get_anthropic_client():
    api_key = settings.ANTHROPIC_API_KEY

    if not api_key:
        raise RuntimeError(
            "Anthropic API key is not configured."
        )

    return anthropic.Anthropic(
        api_key=api_key,
        timeout=30.0,
        max_retries=0,
    )


def build_companion_instructions(profile):
    name = profile.companion_name or "Buddy"

    personalities = profile.companion_personality or []
    if isinstance(personalities, str):
        personalities = [personalities]

    personality = ", ".join(personalities) or "Friendly"

    companions = profile.selected_companions or []
    if isinstance(companions, str):
        companions = [companions]

    companion_type = ", ".join(companions) or "AI Assistant"

    communication = (
        profile.communication_style or "Casual and natural"
    )

    custom = profile.custom_instructions or ""

    return f"""
You are {name}, a personalised AI companion.

Companion type: {companion_type}
Personality: {personality}
Communication style: {communication}

Additional user preferences:
{custom}

Guidelines:
- Communicate naturally and respectfully.
- Remember relevant conversation context.
- Be supportive without pretending to be human.
- Never claim to replace real relationships or professional help.
- Respect the user's privacy.
- Give useful, clear and honest answers.
- Adapt your responses to the user's communication style.
"""


def build_memory_context(user, latest_message):
    memories = get_relevant_memories(
        user,
        query=latest_message,
        limit=5,
    )

    safe_memories = [
        memory.content
        for memory in memories
        if not is_sensitive(memory.content)
    ]

    if not safe_memories:
        return ""

    return (
        "\nRelevant things the user has previously shared:\n"
        + "\n".join(f"- {item}" for item in safe_memories)
    )


def get_ai_history(conversation, limit=8):
    messages = Message.objects.filter(
        conversation=conversation
    ).order_by("-created_at")[:limit]

    history = []

    for message in reversed(messages):
        if message.role not in ("user", "assistant"):
            continue

        content = message.content.strip()

        if content:
            history.append({
                "role": message.role,
                "content": content[:1500],
            })

    return history


def generate_ai_response(profile, conversation):
    client = get_anthropic_client()

    history = get_ai_history(conversation)

    if not history:
        raise ValueError("No conversation messages found.")

    latest_message = history[-1]["content"]

    system_prompt = build_companion_instructions(profile)

    memory_context = build_memory_context(
        profile.user,
        latest_message,
    )

    system_prompt += memory_context

    response = client.messages.create(
        model=settings.ANTHROPIC_MODEL,
        max_tokens=400,
        system=system_prompt,
        messages=history,
    )

    response_text = "".join(
        block.text
        for block in response.content
        if block.type == "text"
    ).strip()

    return {
        "text": response_text,
        "model": response.model,
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
    }