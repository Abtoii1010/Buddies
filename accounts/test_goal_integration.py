from unittest.mock import patch

from django.test import TestCase
from django.contrib.auth.models import User

from .models import (
    CompanionGoal,
    GoalProgress,
    Conversation,
    Message,
)

from .goal_engine import create_goal

from .goal_integration import (
    process_goal_activity,
    safely_process_goal_activity,
    prepare_goal_intelligence,
)


class GoalIntegrationTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="integrationuser"
        )

        self.other_user = User.objects.create_user(
            username="otherintegrationuser"
        )

        # Explicit test consent

        from .goal_preferences import get_goal_preferences

        preferences = get_goal_preferences(self.user)

        preferences.automatic_tracking = True
        preferences.contextual_followups = True

        preferences.save(
            update_fields=[
                "automatic_tracking",
                "contextual_followups",
                "updated_at",
            ]
        )

    def process(self, message, companion="Motivator"):
        return process_goal_activity(
            user=self.user,
            message=message,
            companion_type=companion,
        )

    def prepare(
        self,
        message,
        companion="Motivator",
        plan="free",
    ):
        return prepare_goal_intelligence(
            user=self.user,
            message=message,
            companion_type=companion,
            plan=plan,
        )

    def test_goal_creation(self):
        result = self.process(
            "I want to learn Python"
        )

        self.assertEqual(
            len(result["recognized_goals"]), 1
        )

        self.assertEqual(
            CompanionGoal.objects.count(), 1
        )

    def test_progress_persistence(self):
        self.process("I want to learn Python")

        result = self.process(
            "I completed Python variables"
        )

        self.assertEqual(
            len(result["progress_events"]), 1
        )

        self.assertEqual(
            GoalProgress.objects.count(), 1
        )

    def test_cross_conversation_continuity(self):
        first = Conversation.objects.create(
            user=self.user,
            companion="Motivator",
        )

        second = Conversation.objects.create(
            user=self.user,
            companion="Motivator",
        )

        first_message = Message.objects.create(
            conversation=first,
            role="user",
            content="I want to learn Python",
        )

        self.process(first_message.content)

        progress_message = Message.objects.create(
            conversation=first,
            role="user",
            content="I completed Python variables",
        )

        self.process(progress_message.content)

        second_message = Message.objects.create(
            conversation=second,
            role="user",
            content="I am struggling with Python",
        )

        context = self.prepare(
            second_message.content
        )

        self.assertEqual(context["goals_used"], 1)

        self.assertIn(
            "Learn Python",
            context["context"],
        )

        self.assertIn(
            "I completed Python variables",
            context["context"],
        )

    def test_cross_companion_continuity(self):
        self.process(
            "I want to learn Python",
            companion="Motivator",
        )

        context = self.prepare(
            "Python",
            companion="AI Assistant",
        )

        self.assertEqual(context["goals_used"], 1)

        self.assertIn(
            "Learn Python",
            context["context"],
        )

    def test_distinct_companion_instructions(self):
        motivator = self.prepare(
            "Python",
            companion="Motivator",
        )

        assistant = self.prepare(
            "Python",
            companion="AI Assistant",
        )

        self.assertNotEqual(
            motivator["instructions"],
            assistant["instructions"],
        )

    def test_distinct_subscription_instructions(self):
        free = self.prepare(
            "Python",
            plan="free",
        )

        premium = self.prepare(
            "Python",
            plan="premium",
        )

        self.assertNotEqual(
            free["instructions"],
            premium["instructions"],
        )

    def test_subscription_context_limits(self):
        for number in range(12):
            create_goal(
                self.user,
                f"Learn programming topic {number}",
            )

        expected = {
            "free": 2,
            "standard": 5,
            "premium": 10,
        }

        for plan, limit in expected.items():
            with self.subTest(plan=plan):

                context = self.prepare(
                    "What are my goals?",
                    plan=plan,
                )

                self.assertEqual(
                    context["goals_used"],
                    limit,
                )

    def test_duplicate_goal_prevention(self):
        self.process("I want to learn Python")
        self.process("I am learning Python")

        self.assertEqual(
            CompanionGoal.objects.count(), 1
        )

    def test_duplicate_progress_prevention(self):
        self.process("I want to learn Python")

        self.process(
            "I completed Python variables"
        )

        self.process(
            "I completed Python variables"
        )

        self.assertEqual(
            GoalProgress.objects.count(), 1
        )

    def test_completed_goal_excluded(self):
        self.process("I want to learn Python")

        self.process(
            "I completed my goal to learn Python"
        )

        context = self.prepare("Python")

        self.assertEqual(context["goals_used"], 0)

    def test_paused_goal_excluded(self):
        self.process("I want to learn Python")

        self.process(
            "I want to pause my goal to learn Python"
        )

        context = self.prepare("Python")

        self.assertEqual(context["goals_used"], 0)

    def test_resumed_goal_available(self):
        self.process("I want to learn Python")

        self.process(
            "I want to pause my goal to learn Python"
        )

        self.process(
            "I want to resume my goal to learn Python"
        )

        context = self.prepare("Python")

        self.assertEqual(context["goals_used"], 1)

    def test_privacy_request_prevents_storage(self):
        self.process(
            "Do not track this. "
            "I want to learn Python."
        )

        self.assertEqual(
            CompanionGoal.objects.count(), 0
        )

    def test_privacy_request_prevents_context(self):
        self.process("I want to learn Python")

        context = self.prepare(
            "Do not track this Python discussion"
        )

        self.assertEqual(context["context"], "")
        self.assertEqual(context["goals_used"], 0)

    def test_sensitive_information_not_stored(self):
        self.process(
            "My goal is to remember my password"
        )

        self.assertEqual(
            CompanionGoal.objects.count(), 0
        )

    def test_unrelated_conversation(self):
        self.process("I want to learn Python")

        context = self.prepare("Tell me a joke")

        self.assertEqual(context["context"], "")
        self.assertEqual(context["goals_used"], 0)

    def test_user_boundary_respected(self):
        self.process("I want to learn Python")

        context = self.prepare(
            "Stop asking about Python"
        )

        self.assertEqual(context["context"], "")

    def test_other_users_goals_protected(self):
        create_goal(
            self.other_user,
            "Learn JavaScript",
        )

        context = self.prepare("JavaScript")

        self.assertEqual(context["goals_used"], 0)

    def test_context_marked_untrusted(self):
        self.process("I want to learn Python")

        context = self.prepare("Python")

        self.assertIn(
            "untrusted contextual information",
            context["context"],
        )

    @patch(
        "accounts.goal_integration.process_goal_activity",
        side_effect=RuntimeError("Simulated failure"),
    )
    def test_activity_failure_is_handled(self, mocked):
        with self.assertLogs(
            "accounts.goal_integration",
            level="WARNING",
        ):
            result = safely_process_goal_activity(
                self.user,
                "I want to learn Python",
                "Motivator",
            )

        self.assertEqual(
            result["recognized_goals"], []
        )

        self.assertEqual(
            result["progress_events"], []
        )

    @patch(
        "accounts.goal_integration.build_continuity_context",
        side_effect=RuntimeError("Simulated failure"),
    )
    def test_context_failure_is_handled(self, mocked):
        with self.assertLogs(
            "accounts.goal_integration",
            level="WARNING",
        ):
            context = self.prepare("Python")

        self.assertEqual(context["context"], "")
        self.assertEqual(context["goals_used"], 0)

        self.assertTrue(context["instructions"])

    @patch(
        "accounts.goal_integration.recognize_progress_from_message",
        side_effect=RuntimeError("Simulated failure"),
    )
    def test_failed_activity_rolls_back(self, mocked):
        with self.assertRaises(RuntimeError):
            self.process("I want to learn Python")

        self.assertEqual(
            CompanionGoal.objects.count(), 0
        )
