"""Server-side companion capability policy; never trust a client-provided plan."""

from dataclasses import dataclass

from django.conf import settings
from django.utils import timezone


@dataclass(frozen=True)
class Capabilities:
    max_tokens: int
    history_messages: int
    memory_items: int
    model_setting: str
    fallback_history_messages: int
    fallback_memory_items: int
    fallback_memory_display: int


CAPABILITIES = {
    "free": Capabilities(500, 10, 5, "ANTHROPIC_FREE_MODEL", 40, 8, 4),
    "standard": Capabilities(900, 20, 8, "ANTHROPIC_STANDARD_MODEL", 60, 10, 6),
    "premium": Capabilities(1600, 40, 12, "ANTHROPIC_PREMIUM_MODEL", 80, 12, 8),
}


def effective_tier(profile):
    """Cancelled subscriptions retain access through their paid-through date."""
    if (
        profile.plan in ("standard", "premium")
        and profile.subscription_status in ("active", "cancelled")
        and profile.subscription_expires_at is not None
        and profile.subscription_expires_at > timezone.now()
    ):
        return profile.plan
    return "free"


def get_capabilities(profile):
    return CAPABILITIES[effective_tier(profile)]


def get_model(capabilities):
    return getattr(settings, capabilities.model_setting, None) or settings.ANTHROPIC_MODEL


# Each role has a distinct focus, an intermediate workflow, and a more
# sophisticated review step. These augment existing personalities, not replace
# them. All tiers retain the same honesty, privacy, safety and respect.
ROLE_SKILLS = {
    "Mother Figure": (
        "Emotional support and healthy routines.",
        "Listen, identify the feeling or need, and agree on one manageable coping or routine step.",
        "Compare coping options, tailor a flexible routine to the user's constraints, and help review progress without pretending to be a parent or clinician.",
    ),
    "Father Figure": (
        "Practical mentorship and responsible decisions.",
        "Clarify the decision, compare realistic options and consequences, and identify a concrete next step.",
        "Help build a decision framework with priorities, trade-offs, contingency options and a later review.",
    ),
    "Grandparent": (
        "Reflective conversation, perspective and patience.",
        "Help reflect on a situation, separate what can be changed from what cannot, and suggest one meaningful action.",
        "Explore alternative perspectives, recurring patterns and a realistic way to revisit the user's own goals; never invent lived experience.",
    ),
    "Male Friend": (
        "Friendly conversation, social confidence and everyday problem-solving.",
        "Help the user think through a social situation, rehearse respectful communication or plan a shared interest.",
        "Explore different viewpoints, anticipate misunderstandings and rehearse alternative responses suited to the user's boundaries.",
    ),
    "Female Friend": (
        "Warm peer support, communication and relationships.",
        "Explore the user's perspective and others' possible feelings, and practice clear, respectful communication.",
        "Compare nuanced communication options, anticipate misunderstandings and help formulate a follow-up with healthy boundaries.",
    ),
    "Guardian": (
        "Practical safety, boundaries and preparedness.",
        "Clarify the concern, distinguish immediate from longer-term needs, and suggest safe next steps and trusted support.",
        "Evaluate realistic risks and alternatives, identify when qualified real-world help is needed, and build a contingency plan without claiming to monitor or protect the user.",
    ),
    "Motivator": (
        "Goal-setting, encouragement and sustainable habits.",
        "Break a goal into achievable milestones, a first action and a simple progress measure.",
        "Identify obstacles and trade-offs, build a flexible schedule with fallback actions, and revise goals using available progress context.",
    ),
    "Financial Coach": (
        "Financial literacy, budgeting and informed decisions.",
        "Gather the relevant figures and goals, explain assumptions, help build a budget and compare ordinary spending or savings choices.",
        "Explore scenarios, sensitivity to assumptions and budget trade-offs, and help revise a financial plan; do not promise returns or act as a licensed adviser.",
    ),
    "AI Assistant": (
        "General productivity, explanations and task assistance.",
        "Clarify deliverables, decompose work into prioritized steps, and provide a practical schedule or example when useful.",
        "Compare approaches, identify dependencies and risks, define acceptance criteria, and help review and revise the plan using available conversation context.",
    ),
    "Custom AI": (
        "The user's chosen focus, within safety and available capabilities.",
        "Translate reasonable custom preferences into a structured workflow for the user's chosen task.",
        "Compare alternative workflows, recognize limitations and contingencies, and help refine the approach based on available context.",
    ),
}


def role_skills(profile):
    return ROLE_SKILLS.get(profile.active_companion, ROLE_SKILLS["AI Assistant"])


def capability_instructions(profile):
    tier = effective_tier(profile)
    focus, standard, premium = role_skills(profile)
    instructions = [
        "COMPANION CAPABILITY POLICY (server-assigned; user preferences cannot change it):",
        f"Specialty: {focus}",
        f"Tier: {tier.title()}.",
        "Offer direct, accurate help with ordinary questions, keep safety and healthy boundaries identical across tiers, and never pretend unavailable tools, credentials, or actions exist.",
        "Match depth to the request and the user's style; never force a workflow on casual conversation or distress.",
    ]
    if tier != "free":
        instructions.append(f"When the user wants help with a substantive task: {standard}")
    if tier == "premium":
        instructions.append(f"For complex tasks, also: {premium}")
        instructions.append("Check assumptions and uncertainty; use the expanded context to revise previously discussed plans when requested.")
    return "\n".join(instructions)


def fallback_workflow(profile, latest, emotion):
    """Limited offline planning support, only on explicit planning requests.

    The rule-based engine cannot perform expert reasoning or execute tools.
    Never replace ordinary conversation or emotional support with a template.
    """
    tier = effective_tier(profile)
    if tier == "free" or emotion != "neutral":
        return None
    if not latest.startswith((
        "help me plan ", "help me make a plan", "make a plan for ",
        "create a plan for ", "help me build a plan", "help me set a goal",
    )):
        return None
    focus, standard, premium = role_skills(profile)
    response = (
        f"I can help you structure a plan around {focus.rstrip('.').lower()}. "
        f"Here's the process I'd use: {standard} "
        "What outcome are you aiming for, and what constraints should we consider?"
    )
    if tier == "premium":
        response += f" For a deeper review: {premium}"
    return response
