from django.test import TestCase
from django.contrib.auth.models import User

from .memory_engine import (
    extract_memories_from_message,
    get_relevant_memories,
    _legacy_memory_type,
)

from .goal_preferences import get_goal_preferences

from .goal_integration import (
    process_goal_activity,
    prepare_goal_intelligence,
)

from .models import CompanionGoal


class GoalMemoryAlignmentTests(TestCase):

    def setUp(self):

        self.user = User.objects.create_user(
            username="memoryalignmentuser"
        )

    def test_legacy_goal_extraction_disabled(self):

        memories = extract_memories_from_message(self.user, "I want to learn Python"
        )

        self.assertEqual(memories, [])

    def test_explicit_goal_not_extracted(self):

        memories = extract_memories_from_message(self.user, "My goal is to start a business"
        )

        self.assertEqual(memories, [])

    def test_career_goal_not_extracted(self):

        memories = extract_memories_from_message(self.user, "I want to become a software engineer"
        )

        self.assertEqual(memories, [])

    def test_regular_interest_preserved(self):

        memories = extract_memories_from_message(self.user, "I like football"
        )

        self.assertTrue(memories)

        self.assertTrue(
            all(
                _legacy_memory_type(memory) != "goal"
                for memory in memories
            )
        )

    def test_tracking_disabled(self):

        process_goal_activity(
            self.user,
            "I want to learn Python",
            "Motivator",
        )

        self.assertEqual(
            CompanionGoal.objects.count(),
            0,
        )

    def test_tracking_enabled(self):

        preferences = get_goal_preferences(self.user)

        preferences.automatic_tracking = True

        preferences.save()

        process_goal_activity(
            self.user,
            "I want to learn Python",
            "Motivator",
        )

        self.assertEqual(
            CompanionGoal.objects.count(),
            1,
        )

    def test_no_duplicate_goal_extraction(self):

        preferences = get_goal_preferences(self.user)

        preferences.automatic_tracking = True

        preferences.save()

        message = "I want to learn Python"

        process_goal_activity(
            self.user,
            message,
            "Motivator",
        )

        memories = extract_memories_from_message(self.user, message
        )

        self.assertEqual(memories, [])

        self.assertEqual(
            CompanionGoal.objects.count(),
            1,
        )

    def test_followups_disabled(self):

        preferences = get_goal_preferences(self.user)

        preferences.automatic_tracking = True

        preferences.contextual_followups = False

        preferences.save()

        process_goal_activity(
            self.user,
            "I want to learn Python",
            "Motivator",
        )

        context = prepare_goal_intelligence(
            self.user,
            "Python",
            "Motivator",
            "free",
        )

        self.assertEqual(context["goals_used"], 0)

    def test_followups_enabled(self):

        preferences = get_goal_preferences(self.user)

        preferences.automatic_tracking = True

        preferences.contextual_followups = True

        preferences.save()

        process_goal_activity(
            self.user,
            "I want to learn Python",
            "Motivator",
        )

        context = prepare_goal_intelligence(
            self.user,
            "Python",
            "Motivator",
            "free",
        )

        self.assertEqual(context["goals_used"], 1)

        self.assertIn(
            "Learn Python",
            context["context"],
        )

    def test_privacy_request_respected(self):

        preferences = get_goal_preferences(self.user)

        preferences.automatic_tracking = True

        preferences.save()

        message = (
            "Do not remember this. "
            "I want to learn Python."
        )

        process_goal_activity(
            self.user,
            message,
            "Motivator",
        )

        self.assertEqual(
            extract_memories_from_message(self.user, message),
            [],
        )

        self.assertEqual(
            CompanionGoal.objects.count(),
            0,
        )
