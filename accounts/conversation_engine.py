import random
import re

from .companion_policy import fallback_workflow, get_capabilities

from .memory_engine import (
    extract_memories_from_message,
    get_relevant_memories
)


# ==========================================
# COMPANION PERSONALITIES
# ==========================================

COMPANION_STYLES = {

    "mother figure": "nurturing",
    "father figure": "steady",
    "grandparent": "wise",
    "male friend": "playful",
    "female friend": "expressive",
    "guardian": "protective",
    "motivator": "motivational",
    "financial coach": "professional",
    "ai assistant": "helpful",
    "custom ai": "adaptive",
}


# ==========================================
# ACTIVE COMPANION SETTINGS
# ==========================================

def get_active_settings(profile):

    active = profile.active_companion
    settings_data = profile.companion_settings or {}

    if active and active in settings_data:

        companion = settings_data[active]

        if isinstance(companion, dict):

            return {
                "name": companion.get("name") or active,
                "personality": companion.get(
                    "personality", ["Friendly"]
                ),
                "communicationStyle": companion.get(
                    "communicationStyle",
                    "Casual and natural"
                ),
                "customInstructions": companion.get(
                    "customInstructions", ""
                ),
            }

    return {
        "name": profile.companion_name or "Buddy",
        "personality": profile.companion_personality or ["Friendly"],
        "communicationStyle": (
            profile.communication_style or "Casual and natural"
        ),
        "customInstructions": profile.custom_instructions or "",
    }


# ==========================================
# TEXT UTILITIES
# ==========================================

def clean_text(text):

    return re.sub(
        r"\s+",
        " ",
        str(text).lower().strip()
    )


def contains_phrase(text, phrases):

    return any(
        re.search(
            r"\b" + re.escape(phrase) + r"\b",
            text
        )
        for phrase in phrases
    )


# ==========================================
# PERSONALITY
# ==========================================

def get_personality(profile):

    settings_data = get_active_settings(profile)

    personalities = settings_data.get(
        "personality", ["Friendly"]
    )

    if isinstance(personalities, str):
        personalities = [personalities]

    return [
        str(item).lower()
        for item in personalities
    ]


def get_companion_type(profile):

    return (
        profile.active_companion or "AI Assistant"
    ).lower()


def personality_style(profile):

    companion_type = get_companion_type(profile)

    if companion_type in COMPANION_STYLES:
        return COMPANION_STYLES[companion_type]

    personalities = get_personality(profile)

    if any("funny" in p or "humor" in p for p in personalities):
        return "playful"

    if any("calm" in p for p in personalities):
        return "calm"

    if any("motivat" in p for p in personalities):
        return "motivational"

    if any("professional" in p for p in personalities):
        return "professional"

    if any("thoughtful" in p for p in personalities):
        return "thoughtful"

    return "caring"


# ==========================================
# COMMUNICATION STYLE
# ==========================================

def get_communication_style(profile):

    settings_data = get_active_settings(profile)

    return settings_data.get(
        "communicationStyle",
        "Casual and natural"
    )


def apply_communication_style(response, profile):

    style = get_communication_style(profile)

    response = response.strip()

    if style == "Short and straightforward":

        sentences = re.split(
            r"(?<=[.!?])\s+",
            response
        )

        response = " ".join(sentences[:2])

    return response


# ==========================================
# CONVERSATION HISTORY
# ==========================================

def get_conversation_history(conversation, limit=40):

    messages = list(
        conversation.messages.order_by("-created_at")[:limit]
    )

    messages.reverse()

    return messages


def get_user_messages(messages):

    return [
        message.content
        for message in messages
        if message.role == "user"
    ]


# ==========================================
# LONG-TERM MEMORY
# ==========================================

def get_memory_context(user, latest, limit=8):

    memories = get_relevant_memories(
        user,
        query=latest,
        limit=limit
    )

    if not memories:
        return []

    return [
        {
            "type": memory.memory_type,
            "content": memory.content
        }
        for memory in memories
    ]


def remember_user_information(user, latest):

    return extract_memories_from_message(
        user,
        latest
    )


# ==========================================
# TOPIC DETECTION
# ==========================================

TOPICS = {

    "exams": [
        "exam", "exams", "test", "tests",
        "result", "results", "studying",
        "failed", "passed", "school"
    ],

    "work": [
        "work", "job", "office",
        "business", "career", "boss"
    ],

    "family": [
        "mother", "father", "parents",
        "family", "brother", "sister"
    ],

    "relationships": [
        "relationship", "friendship",
        "partner", "boyfriend", "girlfriend",
        "breakup"
    ],

    "coding": [
        "coding", "programming",
        "website", "developer", "software"
    ],

    "money": [
        "money", "salary", "income",
        "expenses", "broke"
    ]
}


def detect_topic(text):

    for topic, keywords in TOPICS.items():

        if contains_phrase(text, keywords):
            return topic

    return None


def get_previous_topics(messages):

    topics = []

    for message in messages:

        if message.role != "user":
            continue

        topic = detect_topic(
            clean_text(message.content)
        )

        if topic and topic not in topics:
            topics.append(topic)

    return topics


# ==========================================
# EMOTION DETECTION
# ==========================================

EMOTIONS = {

    "sad": [
        "sad", "lonely", "unhappy",
        "heartbroken", "crying", "upset",
        "disappointed", "nobody understands",
        "difficult day", "bad day",
        "feeling down", "going through a lot",
        "having a hard time"
    ],

    "happy": [
        "happy", "excited", "wonderful",
        "amazing", "great news", "proud",
        "feeling good"
    ],

    "angry": [
        "angry", "annoyed", "frustrated",
        "irritated", "furious"
    ],

    "anxious": [
        "worried", "nervous", "scared",
        "anxious", "overthinking",
        "afraid", "stressed"
    ],

    "confused": [
        "confused", "don't understand",
        "not sure", "lost", "uncertain"
    ]
}


def detect_emotion(text):

    for emotion, keywords in EMOTIONS.items():

        if contains_phrase(text, keywords):
            return emotion

    return "neutral"


# ==========================================
# REPETITION PREVENTION
# ==========================================

def choose_response(responses, messages):

    previous_responses = [
        clean_text(message.content)
        for message in messages[-6:]
        if message.role == "assistant"
    ]

    available = [
        response
        for response in responses
        if clean_text(response) not in previous_responses
    ]

    return random.choice(
        available or responses
    )


# ==========================================
# CONVERSATION CONTEXT
# ==========================================

def get_last_topic(messages):

    for message in reversed(messages):

        if message.role == "user":

            topic = detect_topic(
                clean_text(message.content)
            )

            if topic:
                return topic

    return None


def get_recent_user_message(messages, number=3):

    user_messages = get_user_messages(messages)

    return user_messages[-number:]


# ==========================================
# NATURAL CONVERSATION DETECTION
# ==========================================

def is_short_casual_message(text):

    return len(text.split()) <= 5


def get_casual_response(text, messages, style):

    # COMPLIMENTS

    if contains_phrase(text, [
        "you are beautiful",
        "you're beautiful",
        "you are cute",
        "you're cute",
        "you are amazing",
        "you're amazing"
    ]):

        return choose_response([
            "😂 That's a generous compliment. You've got quite the way with words.",
            "Well, look at you being all complimentary today 😂",
            "I'll take that as a very kind review of my conversation skills 😂"
        ], messages)

    # PLAYFUL TEASING

    if contains_phrase(text, [
        "you are annoying",
        "you're annoying",
        "you are silly",
        "you're silly",
        "you are crazy",
        "you're crazy"
    ]):

        return choose_response([
            "😂 What did I do this time?",
            "I see we're choosing violence against my conversation skills today 😂",
            "Okay, I'll behave. Probably. 😂"
        ], messages)

    # LAUGHTER

    if text in [
        "lol", "lmao", "😂", "😂😂",
        "haha", "hahaha", "hehe"
    ]:

        return choose_response([
            "😂 I see you found that funny.",
            "That reaction says enough 😂",
            "Okay, we're having a moment now 😂"
        ], messages)

    # GUESS WHAT

    if contains_phrase(text, [
        "guess what",
        "you know what"
    ]):

        return choose_response([
            "What happened? I'm listening.",
            "Okay, you've got my attention. What's up?",
            "Go on, tell me!"
        ], messages)

    # THINKING / UNCERTAINTY

    if text in ["hmm", "hmmm", "hmmmm", "idk", "i don't know"]:

        return choose_response([
            "Still thinking it through?",
            "That's okay. You don't have to have an answer immediately.",
            "Take your time. What's on your mind?"
        ], messages)

    # GREETINGS

    if re.fullmatch(
        r"(hi|hello|hey|heyy|heyyy|good morning|good afternoon|good evening)[!. ]*",
        text
    ):

        return choose_response([
            "Hey! What's happening?",
            "Hello! How's your day going?",
            "Hey, good to hear from you. What's new?"
        ], messages)

    return None


# ==========================================
# COMPANION RESPONSE STYLE
# ==========================================

def get_companion_response(style, emotion, messages):

    responses = {

        "nurturing": {

            "sad": [
                "That sounds like a lot to carry. You don't have to rush through explaining it.",
                "I'm listening. What has been making things difficult lately?"
            ],

            "neutral": [
                "Tell me what's happening. Let's take it one step at a time.",
                "I'm following. What happened next?",
                "You can talk it through at your own pace."
            ],

            "happy": [
                "That's lovely news! Tell me more about it.",
                "That's something worth celebrating. What happened?"
            ]
        },

        "steady": {

            "sad": [
                "That's a difficult situation. Let's work through it calmly.",
                "I hear you. What do you think would help right now?"
            ],

            "neutral": [
                "Let's look at that carefully. What happened?",
                "I'm following. What are you thinking of doing next?"
            ],

            "happy": [
                "That's good progress. You should give yourself credit for it.",
                "Excellent news. What made the difference?"
            ]
        },

        "wise": {

            "sad": [
                "Some days are harder than others. Take your time telling me about it.",
                "That sounds difficult. What part has been weighing on you most?"
            ],

            "neutral": [
                "Interesting. There's usually more to a situation than we first notice. Tell me more.",
                "Let's think about that carefully."
            ],

            "happy": [
                "What wonderful news. Those little victories matter.",
                "That's lovely. Enjoy the moment."
            ]
        },

        "playful": {

            "sad": [
                "Ah, that sounds rough. What's been going on?",
                "That's a lot. Want to tell me the story?"
            ],

            "neutral": [
                "Okay, you've got my attention. Go on.",
                "Wait, there's probably more to this story 😂",
                "I'm following. What happened next?"
            ],

            "happy": [
                "Now that's the kind of update I like! Tell me everything.",
                "Look at that! What's the good news?"
            ]
        },

        "expressive": {

            "sad": [
                "Oh, that sounds genuinely difficult. What's been happening?",
                "I hear you. Has this been building up for a while?"
            ],

            "neutral": [
                "Okay, I'm following you. Tell me more.",
                "Wait, what happened after that?",
                "That's interesting. How did it turn out?"
            ],

            "happy": [
                "That's so good! What happened?",
                "I love a good update. Tell me more!"
            ]
        },

        "protective": {

            "sad": [
                "I'm sorry things have been difficult. What happened?",
                "Let's think about what would help you feel supported and safe."
            ],

            "neutral": [
                "Let's take a careful look at the situation.",
                "What happened, and what are you concerned about?"
            ],

            "happy": [
                "That's really encouraging. What went well?",
                "Good news! You deserve to appreciate that progress."
            ]
        },

        "motivational": {

            "sad": [
                "A setback doesn't erase the progress you've made. What happened?",
                "Let's take this one step at a time. What feels most important right now?"
            ],

            "neutral": [
                "Let's turn that into a practical next step. What are you aiming for?",
                "What's the main thing you'd like to achieve?"
            ],

            "happy": [
                "That's progress! Give yourself credit for the work behind it.",
                "Excellent! What's your next goal?"
            ]
        },

        "professional": {

            "sad": [
                "That sounds challenging. Let's identify what's causing the difficulty.",
                "I understand. What outcome would be most helpful?"
            ],

            "neutral": [
                "Let's examine the situation and the available options.",
                "What are you trying to accomplish?"
            ],

            "happy": [
                "That's a positive development. What contributed to the result?",
                "Good progress. What would you like to focus on next?"
            ]
        },

        "helpful": {

            "sad": [
                "That sounds difficult. Would talking through it help?",
                "What's been happening?"
            ],

            "neutral": [
                "I'm following. What would you like to explore?",
                "Tell me a little more about that."
            ],

            "happy": [
                "That's great news! What happened?",
                "Glad to hear things are going well. Tell me more."
            ]
        },

        "adaptive": {

            "sad": [
                "That sounds difficult. What has been happening?",
                "I'm listening. Take your time."
            ],

            "neutral": [
                "Tell me more about that.",
                "Interesting. What happened next?"
            ],

            "happy": [
                "That's wonderful! Tell me more.",
                "That's great to hear!"
            ]
        },

        "caring": {

            "sad": [
                "That sounds difficult. What's been weighing on you?",
                "I'm listening. You can take your time."
            ],

            "neutral": [
                "I'm following you. What happened next?",
                "Tell me more about that."
            ],

            "happy": [
                "That's wonderful! What happened?",
                "I'm glad that's going well. Tell me more."
            ]
        }
    }

    companion_responses = responses.get(
        style,
        responses["caring"]
    )

    emotion_responses = companion_responses.get(
        emotion,
        companion_responses["neutral"]
    )

    return choose_response(
        emotion_responses,
        messages
    )


# ==========================================
# EXAM SITUATIONS
# ==========================================

def handle_exam_situation(text, messages, style):

    if contains_phrase(text, [
        "failed", "failed an exam",
        "didn't pass", "did not pass"
    ]):

        responses = {

            "nurturing":
                "Oh, that's disappointing, especially if you worked hard. One result doesn't define you. Have you had a chance to see what went wrong?",

            "steady":
                "That's frustrating. Let's understand what happened and what can be improved before the next attempt.",

            "wise":
                "A disappointing result can still teach you something useful. What do you think made the exam difficult?",

            "motivational":
                "This result is a setback, not the end of your progress. Let's figure out what needs attention next.",

            "professional":
                "Let's identify the areas where you lost marks and consider how to improve your preparation.",

        }

        return responses.get(
            style,
            "That's disappointing. What do you think made the exam difficult?"
        )

    if contains_phrase(text, [
        "passed", "good result",
        "excellent result"
    ]):

        return choose_response([
            "That's fantastic news! You put in the effort, and it paid off.",
            "Congratulations! That's a result worth celebrating.",
            "Well done! How do you feel about the result?"
        ], messages)

    return None


# ==========================================
# MAIN RESPONSE ENGINE
# ==========================================

def generate_response(profile, conversation):

    capabilities = get_capabilities(profile)
    messages = get_conversation_history(
        conversation, limit=capabilities.fallback_history_messages
    )

    user_messages = get_user_messages(
        messages
    )

    if not user_messages:

        return (
            "Hey! Good to have you here. "
            "What's happening?"
        )

    original_latest = user_messages[-1]

    latest = clean_text(original_latest)

    style = personality_style(profile)

    remember_user_information(
        conversation.user,
        original_latest
    )

    memories = get_memory_context(
        conversation.user,
        original_latest,
        limit=capabilities.fallback_memory_items
    )

    emotion = detect_emotion(latest)

    response = None

    # ======================================
    # NATURAL CASUAL CONVERSATION
    # ======================================

    response = get_casual_response(
        latest,
        messages,
        style
    )

    if response:
        return apply_communication_style(
            response,
            profile
        )

    response = fallback_workflow(profile, latest, emotion)
    if response:
        return apply_communication_style(response, profile)

    # ======================================
    # MEMORY QUESTIONS
    # ======================================

    if contains_phrase(latest, [
        "do you remember",
        "what did we discuss",
        "what did i tell you",
        "remember what"
    ]):

        if memories:

            remembered = [
                memory["content"]
                for memory in memories[:capabilities.fallback_memory_display]
            ]

            response = (
                "I remember a few things you've shared: "
                + "; ".join(remembered)
                + ". Is there something specific you'd like to revisit?"
            )

        else:

            topics = get_previous_topics(
                messages[:-1]
            )

            if topics:

                response = (
                    "We've talked about "
                    + ", ".join(topics[-4:])
                    + " in this conversation. "
                    "Which part would you like to revisit?"
                )

            else:

                response = (
                    "I don't have a saved memory to bring up yet, "
                    "but you can remind me what you're thinking of."
                )

    # ======================================
    # HOW ARE YOU?
    # ======================================

    elif contains_phrase(latest, [
        "how are you",
        "how have you been",
        "how are things"
    ]):

        response = choose_response([
            "I'm here and ready for a good conversation. How are things with you?",
            "Ready when you are 😂 What's been happening on your side?",
            "All set to chat. How has your day been?"
        ], messages)

    # ======================================
    # THANK YOU
    # ======================================

    elif contains_phrase(latest, [
        "thank you",
        "thanks",
        "appreciate"
    ]):

        response = choose_response([
            "You're welcome! Glad that helped.",
            "Anytime. What else is on your mind?",
            "You're very welcome!"
        ], messages)

    # ======================================
    # APOLOGIES
    # ======================================

    elif contains_phrase(latest, [
        "sorry",
        "apologize",
        "forgive",
        "forgiveness"
    ]):

        response = (
            "It's okay. What's happened?"
        )

    # ======================================
    # EXAMS
    # ======================================

    elif detect_topic(latest) == "exams":

        response = handle_exam_situation(
            latest,
            messages,
            style
        )

    # ======================================
    # EMOTIONAL RESPONSES
    # ======================================

    if response is None:

        if emotion == "sad":

            response = get_companion_response(
                style,
                "sad",
                messages
            )

        elif emotion == "happy":

            response = get_companion_response(
                style,
                "happy",
                messages
            )

        elif emotion == "angry":

            response = choose_response([
                "Sounds like something has really frustrated you. What happened?",
                "That's clearly bothering you. Want to talk about it?",
                "I can see this has annoyed you. What happened?"
            ], messages)

        elif emotion == "anxious":

            response = choose_response([
                "What's worrying you the most right now?",
                "It sounds like you have a lot on your mind. Let's take it slowly.",
                "Would it help to talk through what's making you nervous?"
            ], messages)

        elif emotion == "confused":

            response = choose_response([
                "Which part is confusing you?",
                "Let's break it down. What part isn't making sense?",
                "That's okay. Let's work through it together."
            ], messages)

    # ======================================
    # GENERAL COMPANION RESPONSE
    # ======================================

    if response is None:

        response = get_companion_response(
            style,
            "neutral",
            messages
        )

    return apply_communication_style(
        response,
        profile
    )