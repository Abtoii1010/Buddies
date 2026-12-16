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


# ==========================================
# ACTIVE COMPANION SETTINGS
# ==========================================

def get_active_companion_settings(profile):

    active = profile.active_companion

    settings_data = profile.companion_settings or {}

    if active and active in settings_data:

        companion = settings_data[active]

        if isinstance(companion, dict):

            return {
                "name": companion.get("name") or active,

                "personality": companion.get(
                    "personality",
                    ["Friendly"]
                ),

                "communicationStyle": companion.get(
                    "communicationStyle",
                    "Casual and natural"
                ),

                "customInstructions": companion.get(
                    "customInstructions",
                    ""
                ),
            }

    companions = profile.selected_companions or []

    if isinstance(companions, str):
        companions = [companions]

    companion_type = active or (
        companions[0] if companions else "AI Assistant"
    )

    return {
        "name": profile.companion_name or companion_type,

        "personality": profile.companion_personality or ["Friendly"],

        "communicationStyle": (
            profile.communication_style or "Casual and natural"
        ),

        "customInstructions": profile.custom_instructions or "",
    }


# ==========================================
# COMMUNICATION STYLE INSTRUCTIONS
# ==========================================

def get_communication_instructions(style):

    styles = {

        "Casual and natural": """
- Speak naturally, like a friendly conversational partner.
- Use everyday language.
- Avoid unnecessarily formal or robotic expressions.
- Keep the conversation relaxed and engaging.
""",

        "Short and straightforward": """
- Keep your responses brief and direct.
- Prioritise the most important information.
- Use simple sentences.
- Avoid unnecessary explanations and repetition.
- Only provide additional details when they are useful or requested.
""",

        "Detailed explanations": """
- Explain ideas clearly and thoroughly.
- Break complicated topics into understandable steps.
- Include examples when they help understanding.
- Explain important details rather than skipping them.
- Organise longer answers so they are easy to follow.
""",

        "Friendly and expressive": """
- Be warm, conversational and expressive.
- Show interest in what the user shares.
- Use natural conversational reactions.
- Keep the interaction lively without becoming excessive.
""",

        "Calm and gentle": """
- Use a calm, patient and gentle tone.
- Avoid sounding rushed or overly enthusiastic.
- Explain things patiently.
- Use reassuring language when appropriate.
- Never pressure the user to share more than they want.
""",
    }

    return styles.get(
        style,
        styles["Casual and natural"]
    )


# ==========================================
# COMPANION INSTRUCTIONS
# ==========================================

def build_companion_instructions(profile):

    companion = get_active_companion_settings(profile)

    name = companion["name"]

    personalities = companion["personality"]

    if isinstance(personalities, str):
        personalities = [personalities]

    personality = ", ".join(
        str(item) for item in personalities
    ) or "Friendly"

    active_type = (
        profile.active_companion or "AI Assistant"
    )

    communication = companion["communicationStyle"]

    custom = companion["customInstructions"]

    communication_rules = get_communication_instructions(
        communication
    )

    return f"""
You are {name}, a personalised AI companion.

COMPANION IDENTITY:
Your companion type is: {active_type}

Your selected personality is: {personality}

COMMUNICATION STYLE:
{communication}

Follow these specific communication instructions:

{communication_rules}

ADDITIONAL USER PREFERENCES:
The following are user-provided preferences. Follow them when
they are appropriate and do not conflict with your core guidelines.

<custom_preferences>
{custom}
</custom_preferences>

CORE GUIDELINES:

- Maintain your assigned companion identity.
- Be supportive, respectful and helpful.
- Remember relevant conversation context.
- Never pretend to be a human being.
- Never claim to have physical experiences or a personal life.
- Do not claim to replace real relationships or professional help.
- Respect the user's privacy.
- Give useful, clear and honest answers.
- Avoid repetitive and generic responses.
- Ask thoughtful follow-up questions when appropriate.
- Adapt your response to the user's selected communication style.
- Do not force every conversation into a question.
- Respond naturally to what the user actually says.
"""


# ==========================================
# MEMORY CONTEXT
# ==========================================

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
        + "\n".join(
            f"- {item}" for item in safe_memories
        )
    )


# ==========================================
# CONVERSATION HISTORY
# ==========================================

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


# ==========================================
# GENERATE AI RESPONSE
# ==========================================

def generate_ai_response(profile, conversation):

    client = get_anthropic_client()

    history = get_ai_history(conversation)

    if not history:

        raise ValueError(
            "No conversation messages found."
        )

    latest_message = history[-1]["content"]

    system_prompt = build_companion_instructions(
        profile
    )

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