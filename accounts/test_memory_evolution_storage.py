from unittest.mock import patch

from django.test import TestCase
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser

from .models import CompanionMemory

from .memory_evolution_storage import (
    apply_memory_evolution,
)


User = get_user_model()


class MemoryEvolutionStorageTests(TestCase):

    def setUp(self):

        self.user = User.objects.create_user(
            username="evolutionuser"
        )

        self.other_user = User.objects.create_user(
            username="otherevolutionuser"
        )

    def remember(
        self,
        content,
        memory_type="interest",
        user=None,
    ):

        return CompanionMemory.objects.create(
            user=user or self.user,
            memory_type=memory_type,
            content=content,
        )

    def exists(self, content):

        return CompanionMemory.objects.filter(
            user=self.user,
            content=content,
        ).exists()

    def test_outdated_interest_removed(self):

        self.remember("I like football")

        result = apply_memory_evolution(
            self.user,
            "I no longer like football",
        )

        self.assertEqual(result["status"], "applied")
        self.assertEqual(result["removed"], 1)
        self.assertFalse(self.exists("I like football"))

    def test_unrelated_interest_preserved(self):

        self.remember("I like football")
        self.remember("I enjoy cooking")

        apply_memory_evolution(
            self.user,
            "I no longer like football",
        )

        self.assertTrue(self.exists("I enjoy cooking"))

    def test_preference_replaced(self):

        self.remember(
            "I prefer short answers",
            "preference",
        )

        result = apply_memory_evolution(
            self.user,
            "I used to prefer short answers but now I prefer detailed answers",
        )

        self.assertEqual(result["replaced"], 1)

        self.assertFalse(
            self.exists("I prefer short answers")
        )

        self.assertTrue(
            self.exists("I prefer detailed answers")
        )

    def test_interest_replaced(self):

        self.remember("I like football")

        apply_memory_evolution(
            self.user,
            "I used to like football but now I like basketball",
        )

        self.assertFalse(self.exists("I like football"))
        self.assertTrue(self.exists("I like basketball"))

    def test_location_replaced(self):

        self.remember(
            "I live in Lagos",
            "personal",
        )

        apply_memory_evolution(
            self.user,
            "I used to live in Lagos but now I live in Abuja",
        )

        self.assertFalse(self.exists("I live in Lagos"))
        self.assertTrue(self.exists("I live in Abuja"))

    def test_targeted_forgetting(self):

        self.remember("I enjoy cooking")

        result = apply_memory_evolution(
            self.user,
            "Forget that I enjoy cooking",
        )

        self.assertEqual(result["action"], "forget")
        self.assertFalse(self.exists("I enjoy cooking"))

    def test_case_insensitive_matching(self):

        self.remember("I LIKE FOOTBALL")

        apply_memory_evolution(
            self.user,
            "I no longer like football",
        )

        self.assertFalse(self.exists("I LIKE FOOTBALL"))

    def test_other_user_memory_protected(self):

        self.remember("I like football")

        other = self.remember(
            "I like football",
            user=self.other_user,
        )

        apply_memory_evolution(
            self.user,
            "I no longer like football",
        )

        self.assertTrue(
            CompanionMemory.objects.filter(
                pk=other.pk
            ).exists()
        )

    def test_partial_match_not_deleted(self):

        self.remember("I like football and basketball")

        result = apply_memory_evolution(
            self.user,
            "I no longer like football",
        )

        self.assertEqual(result["status"], "not_found")

        self.assertTrue(
            self.exists("I like football and basketball")
        )

    def test_ambiguous_forget_not_deleted(self):

        self.remember("I like football")

        result = apply_memory_evolution(
            self.user,
            "Forget about football",
        )

        self.assertEqual(result["status"], "not_found")
        self.assertTrue(self.exists("I like football"))

    def test_missing_memory_not_created(self):

        result = apply_memory_evolution(
            self.user,
            "I used to like football but now I like basketball",
        )

        self.assertEqual(result["status"], "not_found")

        self.assertFalse(
            CompanionMemory.objects.filter(
                user=self.user
            ).exists()
        )

    def test_duplicate_replacement_prevented(self):

        self.remember("I like football")
        self.remember("I like basketball")

        apply_memory_evolution(
            self.user,
            "I used to like football but now I like basketball",
        )

        self.assertEqual(
            CompanionMemory.objects.filter(
                user=self.user,
                content="I like basketball",
            ).count(),
            1,
        )

    def test_duplicate_old_memories_removed(self):

        self.remember("I like football")
        self.remember("I LIKE FOOTBALL")

        result = apply_memory_evolution(
            self.user,
            "I no longer like football",
        )

        self.assertEqual(result["removed"], 2)

    def test_uncertain_change_ignored(self):

        self.remember("I like football")

        apply_memory_evolution(
            self.user,
            "Maybe I no longer like football",
        )

        self.assertTrue(self.exists("I like football"))

    def test_privacy_request_ignored(self):

        self.remember("I like football")

        apply_memory_evolution(
            self.user,
            "Do not save this. I no longer like football",
        )

        self.assertTrue(self.exists("I like football"))

    def test_regular_message_ignored(self):

        self.remember("I like football")

        result = apply_memory_evolution(
            self.user,
            "How are you today?",
        )

        self.assertFalse(result["recognized"])
        self.assertTrue(self.exists("I like football"))

    def test_legacy_goal_memory_protected(self):

        self.remember(
            "I want to learn Python",
            "goal",
        )

        apply_memory_evolution(
            self.user,
            "Forget that I want to learn Python",
        )

        self.assertTrue(
            self.exists("I want to learn Python")
        )

    def test_memory_type_isolation(self):

        self.remember(
            "I like football",
            "personal",
        )

        apply_memory_evolution(
            self.user,
            "I no longer like football",
        )

        self.assertTrue(self.exists("I like football"))

    def test_unauthenticated_user_rejected(self):

        result = apply_memory_evolution(
            AnonymousUser(),
            "Forget that I like football",
        )

        self.assertEqual(
            result["status"],
            "unauthorized",
        )

    def test_replacement_failure_preserves_old_memory(self):

        self.remember("I like football")

        with patch(
            "accounts.memory_evolution_storage.save_memory",
            return_value=None,
        ):

            result = apply_memory_evolution(
                self.user,
                "I used to like football but now I like basketball",
            )

        self.assertEqual(
            result["status"],
            "replacement_failed",
        )

        self.assertTrue(self.exists("I like football"))

        self.assertFalse(
            self.exists("I like basketball")
        )

    def test_exception_rolls_back_replacement(self):

        self.remember("I like football")

        def failing_save(user, memory_type, content):

            CompanionMemory.objects.create(
                user=user,
                memory_type=memory_type,
                content=content,
            )

            raise RuntimeError("Simulated storage failure")

        with patch(
            "accounts.memory_evolution_storage.save_memory",
            side_effect=failing_save,
        ):

            with self.assertRaises(RuntimeError):

                apply_memory_evolution(
                    self.user,
                    "I used to like football but now I like basketball",
                )

        self.assertTrue(self.exists("I like football"))

        self.assertFalse(
            self.exists("I like basketball")
        )

    def test_repeated_invalidation_safe(self):

        self.remember("I like football")

        first = apply_memory_evolution(
            self.user,
            "I no longer like football",
        )

        second = apply_memory_evolution(
            self.user,
            "I no longer like football",
        )

        self.assertEqual(first["status"], "applied")
        self.assertEqual(second["status"], "not_found")
