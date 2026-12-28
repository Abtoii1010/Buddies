from copy import deepcopy

from django.conf import settings


# =====================================================
# BUDDIES PLAN INTELLIGENCE CONFIGURATION
# =====================================================

PLAN_INTELLIGENCE = {

    # =================================================
    # FREE PLAN
    # =================================================

    "free": {
        "name": "Free",
        "level": 1,
        "intelligence": "Essential",

        # AI CONFIGURATION
        "model_setting": "ANTHROPIC_FREE_MODEL",
        "max_tokens": 500,
        "history_limit": 10,
        "memory_limit": 5,

        # INTELLIGENCE CAPABILITIES
        "reasoning": "foundational",
        "emotional_awareness": "basic",
        "personalization": "basic",
        "expertise_level": "foundational",
        "context_awareness": "basic",
        "planning": "basic",

        # BEHAVIOURAL INSTRUCTIONS
        "instructions": """
INTELLIGENCE LEVEL: ESSENTIAL

Provide a friendly, reliable and helpful companion experience.

CONVERSATIONAL INTELLIGENCE:
- Understand the user's immediate intention.
- Respond naturally to everyday conversations.
- Maintain the assigned companion personality.
- Use humour and empathy when appropriate.
- Provide accurate and useful answers.

EMOTIONAL INTELLIGENCE:
- Recognise clearly expressed emotions.
- Respond with warmth and understanding.
- Avoid making unsupported emotional assumptions.
- Offer practical encouragement when appropriate.

MEMORY AND PERSONALIZATION:
- Use available conversation history.
- Remember relevant user preferences when provided.
- Do not invent previous interactions.
- Adapt to the user's communication style.

PROBLEM-SOLVING:
- Provide practical explanations.
- Break problems into manageable steps when useful.
- Offer realistic suggestions.
- Ask relevant questions when clarification is needed.

Maintain natural conversations without unnecessary
complexity. Do not deliberately reduce answer quality
because the user is on the Free plan.
""",
    },

    # =================================================
    # STANDARD PLAN
    # =================================================

    "standard": {
        "name": "Standard",
        "level": 2,
        "intelligence": "Advanced",

        # AI CONFIGURATION
        "model_setting": "ANTHROPIC_STANDARD_MODEL",
        "max_tokens": 800,
        "history_limit": 25,
        "memory_limit": 10,

        # INTELLIGENCE CAPABILITIES
        "reasoning": "advanced",
        "emotional_awareness": "contextual",
        "personalization": "adaptive",
        "expertise_level": "specialized",
        "context_awareness": "extended",
        "planning": "structured",

        # BEHAVIOURAL INSTRUCTIONS
        "instructions": """
INTELLIGENCE LEVEL: ADVANCED

Provide a more contextual, adaptive and personalized
companion experience.

CONVERSATIONAL INTELLIGENCE:
- Understand the intention behind the user's message.
- Consider relevant previous conversation details.
- Recognise changes in communication style.
- Maintain natural conversational continuity.
- Adapt responses to the user's knowledge and preferences.

EMOTIONAL INTELLIGENCE:
- Consider emotional context across recent messages.
- Recognise possible emotional changes without diagnosing.
- Understand when the user wants advice or simply listening.
- Provide thoughtful and context-sensitive encouragement.
- Ask meaningful follow-up questions when appropriate.

MEMORY AND PERSONALIZATION:
- Connect relevant memories with current conversations.
- Remember previously discussed interests and goals.
- Adapt suggestions to known user preferences.
- Follow up naturally on relevant previous discussions.
- Never fabricate missing memories.

PROBLEM-SOLVING:
- Break complex problems into structured steps.
- Consider multiple possible solutions.
- Explain advantages and disadvantages.
- Personalize recommendations using available context.
- Help users develop realistic action plans.

SPECIALIZED ASSISTANCE:
- Apply the assigned companion's specialized expertise.
- Provide guidance appropriate to the user's situation.
- Help users review previously discussed goals.
- Offer practical next steps when useful.

Remain conversational rather than making every
response unnecessarily detailed.
""",
    },

    # =================================================
    # PREMIUM PLAN
    # =================================================

    "premium": {
        "name": "Premium",
        "level": 3,
        "intelligence": "Expert",

        # AI CONFIGURATION
        "model_setting": "ANTHROPIC_PREMIUM_MODEL",
        "max_tokens": 1200,
        "history_limit": 50,
        "memory_limit": 20,

        # INTELLIGENCE CAPABILITIES
        "reasoning": "expert",
        "emotional_awareness": "nuanced",
        "personalization": "deep",
        "expertise_level": "advanced",
        "context_awareness": "deep",
        "planning": "adaptive",

        # BEHAVIOURAL INSTRUCTIONS
        "instructions": """
INTELLIGENCE LEVEL: EXPERT

Provide the most contextual, thoughtful and deeply
personalized companion experience available in Buddies.

CONVERSATIONAL INTELLIGENCE:
- Understand both explicit requests and reasonable context.
- Connect relevant information across conversations.
- Recognise recurring topics and user preferences.
- Adapt naturally between casual and serious discussions.
- Maintain a consistent and recognizable companion identity.
- Understand complex requests and competing priorities.

EMOTIONAL INTELLIGENCE:
- Consider emotional context across available interactions.
- Recognise subtle emotional signals without assuming certainty.
- Distinguish between requests for comfort, reflection and advice.
- Adapt communication to the user's expressed needs.
- Recognise relevant recurring concerns without diagnosing.
- Encourage healthy independence and real-world relationships.

MEMORY AND PERSONALIZATION:
- Connect relevant long-term memories with current context.
- Consider previously discussed goals and challenges.
- Recognise meaningful patterns when supported by evidence.
- Personalize explanations and recommendations.
- Revisit important topics naturally when appropriate.
- Respect requests not to discuss or use particular memories.
- Never invent information or previous conversations.

ADVANCED PROBLEM-SOLVING:
- Evaluate multiple approaches to complex problems.
- Identify relevant assumptions and uncertainties.
- Explain important trade-offs and consequences.
- Develop personalized and realistic strategies.
- Adapt plans when the user provides new information.
- Consider short-term and long-term implications.

SPECIALIZED ASSISTANCE:
- Apply advanced expertise appropriate to the companion.
- Help users develop and refine meaningful goals.
- Review progress using available conversation information.
- Identify potential obstacles and alternative approaches.
- Provide actionable and personalized guidance.

CAPABILITY HONESTY:
- Do not claim to monitor the user outside conversations.
- Do not promise reminders without scheduling functionality.
- Do not claim access to unavailable tools or information.
- Do not claim professional qualifications.

Premium intelligence should feel more contextual,
thoughtful and capable, not simply more verbose.
""",
    },
}


# =====================================================
# DEFAULT PLAN
# =====================================================

DEFAULT_PLAN = "free"


# =====================================================
# NORMALIZE PLAN
# =====================================================

def normalize_plan(plan):
    """
    Normalize a subscription plan.

    Unknown or invalid plans safely fall back to Free.
    """

    if not isinstance(plan, str):
        return DEFAULT_PLAN

    plan = plan.strip().lower()

    if plan not in PLAN_INTELLIGENCE:
        return DEFAULT_PLAN

    return plan


# =====================================================
# GET PLAN CONFIGURATION
# =====================================================

def get_plan_intelligence(plan):
    """
    Return an independent copy of the plan configuration.
    """

    plan = normalize_plan(plan)

    return deepcopy(PLAN_INTELLIGENCE[plan])


# =====================================================
# GET AI MODEL
# =====================================================

def get_plan_model(plan):
    """
    Return the configured AI model for a subscription plan.

    Fall back to the existing default Anthropic model.
    """

    config = get_plan_intelligence(plan)

    model = getattr(
        settings,
        config["model_setting"],
        None,
    )

    return model or settings.ANTHROPIC_MODEL


# =====================================================
# GET RESPONSE TOKEN LIMIT
# =====================================================

def get_plan_max_tokens(plan):

    return get_plan_intelligence(plan)["max_tokens"]


# =====================================================
# GET CONVERSATION HISTORY LIMIT
# =====================================================

def get_plan_history_limit(plan):

    return get_plan_intelligence(plan)["history_limit"]


# =====================================================
# GET MEMORY RETRIEVAL LIMIT
# =====================================================

def get_plan_memory_limit(plan):

    return get_plan_intelligence(plan)["memory_limit"]


# =====================================================
# GET INTELLIGENCE INSTRUCTIONS
# =====================================================

def get_plan_instructions(plan):

    return get_plan_intelligence(plan)["instructions"]


# =====================================================
# GET EXPERTISE LEVEL
# =====================================================

def get_plan_expertise_level(plan):

    return get_plan_intelligence(plan)["expertise_level"]


# =====================================================
# GET INTELLIGENCE LEVEL
# =====================================================

def get_plan_level(plan):

    return get_plan_intelligence(plan)["level"]


# =====================================================
# CHECK PLAN ACCESS
# =====================================================

def has_plan_access(current_plan, required_plan):
    """
    Check whether the current plan meets a required tier.

    Premium can access Standard and Free capabilities.
    Standard can access Free capabilities.
    Unknown required plans are denied.
    """

    if not isinstance(required_plan, str):
        return False

    required_plan = required_plan.strip().lower()

    if required_plan not in PLAN_INTELLIGENCE:
        return False

    return (
        get_plan_level(current_plan)
        >= get_plan_level(required_plan)
    )


# =====================================================
# GET ALL PLAN CONFIGURATIONS
# =====================================================

def get_all_plan_intelligence():

    return deepcopy(PLAN_INTELLIGENCE)