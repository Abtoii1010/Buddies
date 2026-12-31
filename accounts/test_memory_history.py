from django.contrib.auth import get_user_model
from django.test import TestCase
from unittest.mock import patch

from .models import (
    Conversation,
    Message,
    CompanionMemory,
)

from .memory_history import (
    exclude_matching_history,
    get_protected_history,
)

from .memory_evolution_storage import (
    apply_memory_evolution,
)


User = get_user_model()


class MemoryHistoryProtectionTests(TestCase):

    def setUp(self):

        self.user = User.objects.create_user(
            username="history_user",
            email="history@example.com",
            password="TestPassword123!",
        )

        self.other_user = User.objects.create_user(
            username="other_history_user",
            email="other@example.com",
            password="TestPassword123!",
        )

        self.conversation = Conversation.objects.create(
            user=self.user,
            companion="AI Assistant",
        )

        self.second_conversation = Conversation.objects.create(
            user=self.user,
            companion="Male Friend",
        )

        self.other_conversation = Conversation.objects.create(
            user=self.other_user,
            companion="AI Assistant",
        )

    def create_message(
        self,
        content,
        conversation=None,
        role="user",
    ):

        return Message.objects.create(
            conversation=conversation or self.conversation,
            role=role,
            content=content,
        )

    def create_memory(
        self,
        content,
        memory_type="interest",
    ):

        return CompanionMemory.objects.create(
            user=self.user,
            memory_type=memory_type,
            content=content,
        )

    def test_matching_message_excluded(self):

        message = self.create_message("I like football")

        count = exclude_matching_history(
            self.user,
            "I like football",
        )

        message.refresh_from_db()

        self.assertEqual(count, 1)
        self.assertTrue(message.excluded_from_ai_context)

    def test_unrelated_message_preserved(self):

        message = self.create_message("I enjoy programming")

        exclude_matching_history(
            self.user,
            "I like football",
        )

        message.refresh_from_db()

        self.assertFalse(message.excluded_from_ai_context)

    def test_original_content_preserved(self):

        message = self.create_message("I like football")

        exclude_matching_history(
            self.user,
            "I like football",
        )

        message.refresh_from_db()

        self.assertEqual(message.content, "I like football")

    def test_case_insensitive_matching(self):

        message = self.create_message("I LIKE FOOTBALL")

        exclude_matching_history(
            self.user,
            "i like football",
        )

        message.refresh_from_db()

        self.assertTrue(message.excluded_from_ai_context)

    def test_cross_conversation_protection(self):

        first = self.create_message("I like football")

        second = self.create_message(
            "I like football",
            conversation=self.second_conversation,
        )

        count = exclude_matching_history(
            self.user,
            "I like football",
        )

        first.refresh_from_db()
        second.refresh_from_db()

        self.assertEqual(count, 2)
        self.assertTrue(first.excluded_from_ai_context)
        self.assertTrue(second.excluded_from_ai_context)

    def test_other_user_isolation(self):

        message = self.create_message(
            "I like football",
            conversation=self.other_conversation,
        )

        exclude_matching_history(
            self.user,
            "I like football",
        )

        message.refresh_from_db()

        self.assertFalse(message.excluded_from_ai_context)

    def test_assistant_message_protection(self):

        message = self.create_message(
            "You told me: I like football",
            role="assistant",
        )

        exclude_matching_history(
            self.user,
            "I like football",
        )

        message.refresh_from_db()

        self.assertTrue(message.excluded_from_ai_context)

    def test_protected_history_filters_messages(self):

        old = self.create_message("I like football")
        current = self.create_message("Hello Buddy")

        exclude_matching_history(
            self.user,
            "I like football",
        )

        history = get_protected_history(self.conversation)

        self.assertNotIn(old, history)
        self.assertIn(current, history)

    def test_repeated_exclusion(self):

        self.create_message("I like football")

        first = exclude_matching_history(
            self.user,
            "I like football",
        )

        second = exclude_matching_history(
            self.user,
            "I like football",
        )

        self.assertEqual(first, 1)
        self.assertEqual(second, 0)

    def test_empty_target_ignored(self):

        message = self.create_message("Hello Buddy")

        count = exclude_matching_history(self.user, "")

        message.refresh_from_db()

        self.assertEqual(count, 0)
        self.assertFalse(message.excluded_from_ai_context)

    def test_forgetting_excludes_history(self):

        self.create_memory("I like football")
        message = self.create_message("I like football")

        result = apply_memory_evolution(
            self.user,
            "Forget that I like football",
        )

        message.refresh_from_db()

        self.assertEqual(result["status"], "applied")
        self.assertTrue(message.excluded_from_ai_context)

    def test_invalidation_excludes_history(self):

        self.create_memory("I like football")
        message = self.create_message("I like football")

        result = apply_memory_evolution(
            self.user,
            "I no longer like football",
        )

        message.refresh_from_db()

        self.assertEqual(result["status"], "applied")
        self.assertTrue(message.excluded_from_ai_context)

    def test_replacement_excludes_old_history(self):

        self.create_memory("I like football")
        old = self.create_message("I like football")
        new = self.create_message("I like basketball")

        result = apply_memory_evolution(
            self.user,
            "I used to like football, but now I like basketball",
        )

        old.refresh_from_db()
        new.refresh_from_db()

        self.assertEqual(result["status"], "applied")
        self.assertTrue(old.excluded_from_ai_context)
        self.assertFalse(new.excluded_from_ai_context)

    def test_missing_memory_preserves_history(self):

        message = self.create_message("I like football")

        result = apply_memory_evolution(
            self.user,
            "Forget that I like football",
        )

        message.refresh_from_db()

        self.assertEqual(result["status"], "not_found")
        self.assertFalse(message.excluded_from_ai_context)

    def test_regular_message_preserves_history(self):

        message = self.create_message("I like football")

        apply_memory_evolution(
            self.user,
            "Hello Buddy",
        )

        message.refresh_from_db()

        self.assertFalse(message.excluded_from_ai_context)

    def test_history_failure_rolls_back_memory_deletion(self):

        memory = self.create_memory("I like football")

        with patch(
            "accounts.memory_evolution_storage.exclude_matching_history",
            side_effect=RuntimeError("Simulated history failure"),
        ):

            with self.assertRaises(RuntimeError):

                apply_memory_evolution(
                    self.user,
                    "Forget that I like football",
                )

        self.assertTrue(
            CompanionMemory.objects.filter(
                pk=memory.pk
            ).exists()
        )
