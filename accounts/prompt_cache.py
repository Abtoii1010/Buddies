from django.conf import settings


# ==========================================
# BUDDIES PROMPT CACHE ENGINE
# ==========================================

def is_prompt_caching_enabled():

    return getattr(
        settings,
        "AI_PROMPT_CACHING_ENABLED",
        False,
    ) is True


def build_system_payload(
    stable_prompt,
    dynamic_prompt="",
):

    stable_prompt = stable_prompt.strip()
    dynamic_prompt = dynamic_prompt.strip()

    if not is_prompt_caching_enabled():

        return "\n\n".join(
            section
            for section in (
                stable_prompt,
                dynamic_prompt,
            )
            if section
        )

    blocks = []

    if stable_prompt:

        blocks.append({
            "type": "text",
            "text": stable_prompt,
            "cache_control": {
                "type": "ephemeral",
                "ttl": "5m",
            },
        })

    if dynamic_prompt:

        blocks.append({
            "type": "text",
            "text": dynamic_prompt,
        })

    return blocks
