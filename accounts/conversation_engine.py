import random
import re

from .memory_engine import (
    extract_memories_from_message,
    get_relevant_memories
)


# ==========================================
# ACTIVE COMPANION SETTINGS
# ==========================================

def get_active_settings(profile):

    active = profile.active_companion

    settings_data = profile.companion_settings or {}

    if active and active in settings_data:

        companion = settings_data[active]

        if isinstance(companion, dict):
            return companion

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
        text.lower().strip()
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
        "personality",
        ["Friendly"]
    )

    if isinstance(personalities, str):
        personalities = [personalities]

    return [
        str(item).lower()
        for item in personalities
    ]


def get_companion_type(profile):

    return (
        profile.active_companion or "friend"
    ).lower()


def personality_style(profile):

    personalities = get_personality(profile)

    if any(
        "funny" in p or "humor" in p
        for p in personalities
    ):
        return "funny"

    if any(
        "calm" in p or "quiet" in p
        for p in personalities
    ):
        return "calm"

    if any(
        "motivat" in p
        for p in personalities
    ):
        return "motivational"

    return "caring"


# ==========================================
# CONVERSATION HISTORY
# ==========================================

def get_conversation_history(conversation):

    messages = list(
        conversation.messages.order_by("-created_at")[:40]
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

def get_memory_context(user, latest):

    memories = get_relevant_memories(
        user,
        query=latest,
        limit=8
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
# SITUATION RESPONSES
# ==========================================

def handle_exam_situation(text, messages):

    if contains_phrase(text, [
        "failed", "failed an exam",
        "didn't pass", "did not pass"
    ]):

        return (
            "I'm sorry. I imagine that result is disappointing, "
            "especially if you were hoping for something better. "
            "Had you spent much time preparing for that exam?"
        )

    if contains_phrase(text, [
        "studied for weeks",
        "studied hard",
        "prepared for weeks",
        "worked hard"
    ]):

        return (
            "That makes the disappointment understandable. "
            "You put real effort into preparing. "
            "Have you had a chance to understand what went wrong?"
        )

    if contains_phrase(text, [
        "passed", "good result",
        "excellent result"
    ]):

        return (
            "That's great news! Your effort paid off. "
            "Were you expecting that result?"
        )

    return (
        "Let's talk about the exam. "
        "What happened, and how are you feeling about it?"
    )


# ==========================================
# MAIN RESPONSE ENGINE
# ==========================================

def generate_response(profile, conversation):

    messages = get_conversation_history(
        conversation
    )

    user_messages = get_user_messages(
        messages
    )

    if not user_messages:

        return (
            "Hey! I'm glad you're here. "
            "How has your day been?"
        )

    latest = clean_text(
        user_messages[-1]
    )

    style = personality_style(profile)

    remember_user_information(
        conversation.user,
        user_messages[-1]
    )

    memories = get_memory_context(
        conversation.user,
        latest
    )

    topic = detect_topic(latest)

    previous_topic = get_last_topic(
        messages[:-1]
    )

    emotion = detect_emotion(latest)

    # GREETINGS

    if re.fullmatch(
        r"(hi|hello|hey|good morning|good afternoon|good evening)[!. ]*",
        latest
    ):

        return choose_response([
            "Hey! It's nice hearing from you. How have you been?",
            "Hello! What's been happening in your world lately?",
            "Hey, welcome back! How has your day treated you?"
        ], messages)

    # MEMORY QUESTIONS

    if contains_phrase(latest, [
        "do you remember",
        "what did we discuss",
        "what did i tell you",
        "remember what"
    ]):

        if memories:

            remembered = [
                memory["content"]
                for memory in memories[:4]
            ]

            return (
                "I remember a few things you've shared with me: "
                + "; ".join(remembered)
                + ". Is there something specific you'd like to revisit?"
            )

        topics = get_previous_topics(
            messages[:-1]
        )

        if topics:

            return (
                "From this conversation, we've talked about "
                + ", ".join(topics[-4:])
                + ". Which part would you like to revisit?"
            )

        return (
            "I can look through what you've shared with me, "
            "but I don't have a saved memory to bring up yet."
        )

    # HOW ARE YOU?

    if contains_phrase(latest, [
        "how are you",
        "how have you been",
        "how are things"
    ]):

        return (
            "I'm doing well, thanks for asking! "
            "How have things been going on your side?"
        )

    # EXAMS

    if topic == "exams" or previous_topic == "exams":

        return handle_exam_situation(
            latest,
            messages
        )

    # EMOTIONS

    if emotion == "sad":

        return choose_response([
            "I'm sorry you're having such a difficult time. "
            "Has something happened recently?",

            "That sounds difficult. I don't want to assume "
            "what you're going through. Would you like to tell me more?",

            "I hear you. What's been weighing on your mind lately?"
        ], messages)

    if emotion == "happy":

        return choose_response([
            "That's wonderful! What happened?",
            "I'm glad to hear that. What's the best part?",
            "That's exciting! Tell me more."
        ], messages)

    if emotion == "angry":

        return (
            "It sounds like something has really frustrated you. "
            "What happened?"
        )

    if emotion == "anxious":

        return (
            "It sounds like you have a lot on your mind. "
            "What's worrying you the most right now?"
        )

    if emotion == "confused":

        return (
            "It's okay not to have everything figured out. "
            "Which part are you finding difficult?"
        )

    # APOLOGIES

    if contains_phrase(latest, [
        "sorry", "apologize",
        "forgive", "forgiveness"
    ]):

        return (
            "Thank you for being open about that. "
            "What happened that made you feel you needed to apologize?"
        )

    # THANK YOU

    if contains_phrase(latest, [
        "thank you", "thanks", "appreciate"
    ]):

        return (
            "You're welcome! I'm glad I could help. "
            "What else is on your mind?"
        )

    # PERSONALITY

    if style == "funny":

        responses = [
            "Okay, you've got my attention. What happened next?",
            "Wait, don't leave out the interesting details!",
            "I need the full story. Go on!"
        ]

    elif style == "motivational":

        responses = [
            "Let's work through this one step at a time. "
            "What's the next thing you can do?",

            "Every experience gives us something to learn. "
            "What do you think about the situation?",

            "You don't have to figure everything out today. "
            "Let's start with what matters most."
        ]

    elif style == "calm":

        responses = [
            "I'm listening. Take your time.",
            "Let's think about that together. What happened?",
            "That's worth exploring. Tell me more."
        ]

    else:

        responses = [
            "I'm following you. What happened next?",
            "I see. What was going through your mind?",
            "Tell me more about that. I'd like to understand.",
            "How do you feel about everything now?"
        ]

    return choose_response(
        responses,
        messages
    )