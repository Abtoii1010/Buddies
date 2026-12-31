from unittest.mock import patch

from django.test import TestCase, SimpleTestCase
from django.contrib.auth import get_user_model

from .models import CompanionMemory

from .memory_evolution_integration import (
    safely_apply_memory_evolution,
    build_memory_evolution_instructions,
    should_skip_memory_extraction,
)


User = get_user_model()


class MemoryEvolutionIntegrationTests(TestCase):

    def setUp(self):

        self.user = User.objects.create_user(
            username="memoryintegrationuser"
        )

        CompanionMemory.objects.create(
            user=self.user,
            memory_type="interest",
            content="I like football",
        )

    def test_successful_invalidation(self):

        result = safely_apply_memory_evolution(
            self.user,
            "I no longer like football",
        )

        self.assertEqual(result["status"], "applied")

        self.assertFalse(
            CompanionMemory.objects.filter(
                user=self.user,
                content="I like football",
            ).exists()
        )

    def test_successful_replacement(self):

        result = safely_apply_memory_evolution(
            self.user,
            "I used to like football but now I like basketball",
        )

        self.assertEqual(result["status"], "applied")

        self.assertTrue(
            CompanionMemory.objects.filter(
                user=self.user,
                content="I like basketball",
            ).exists()
        )

    def test_successful_forgetting(self):

        result = safely_apply_memory_evolution(
            self.user,
            "Forget that I like football",
        )

        self.assertEqual(result["action"], "forget")
        self.assertEqual(result["status"], "applied")

    def test_regular_message_preserves_memory(self):

        result = safely_apply_memory_evolution(
            self.user,
            "How are you today?",
        )

        self.assertFalse(result["recognized"])

        self.assertTrue(
            CompanionMemory.objects.filter(
                user=self.user,
                content="I like football",
            ).exists()
        )

    def test_storage_failure_handled(self):

        with patch(
            "accounts.memory_evolution_integration.apply_memory_evolution",
            side_effect=RuntimeError("Simulated failure"),
        ):

            result = safely_apply_memory_evolution(
                self.user,
                "Forget that I like football",
            )

        self.assertEqual(result["status"], "failed")

        self.assertTrue(
            should_skip_memory_extraction(result)
        )


class MemoryEvolutionInstructionTests(SimpleTestCase):

    def test_regular_message_has_no_instructions(self):

        result = {
            "recognized": False,
            "status": "ignored",
        }

        self.assertEqual(
            build_memory_evolution_instructions(result),
            "",
        )

    def test_forgetting_instruction(self):

        result = {
            "recognized": True,
            "action": "forget",
            "status": "applied",
        }

        instructions = build_memory_evolution_instructions(
            result
        )

        self.assertIn("removed", instructions)
        self.assertIn("chat history", instructions)

    def test_invalidation_instruction(self):

        result = {
            "recognized": True,
            "action": "invalidate",
            "status": "applied",
        }

        self.assertIn(
            "outdated",
            build_memory_evolution_instructions(result),
        )

    def test_replacement_instruction(self):

        result = {
            "recognized": True,
            "action": "replace",
            "status": "applied",
        }

        self.assertIn(
            "corrected information",
            build_memory_evolution_instructions(result),
        )

    def test_missing_memory_does_not_claim_deletion(self):

        result = {
            "recognized": True,
            "action": "forget",
            "status": "not_found",
        }

        self.assertIn(
            "Do not claim successful deletion",
            build_memory_evolution_instructions(result),
        )

    def test_failure_does_not_claim_success(self):

        result = {
            "recognized": False,
            "status": "failed",
        }

        self.assertIn(
            "Do not claim",
            build_memory_evolution_instructions(result),
        )

    def test_recognized_change_skips_extraction(self):

        self.assertTrue(
            should_skip_memory_extraction({
                "recognized": True,
                "status": "applied",
            })
        )

    def test_unmatched_change_skips_extraction(self):

        self.assertTrue(
            should_skip_memory_extraction({
                "recognized": True,
                "status": "not_found",
            })
        )

    def test_regular_message_allows_extraction(self):

        self.assertFalse(
            should_skip_memory_extraction({
                "recognized": False,
                "status": "ignored",
            })
        )

    def test_invalid_result_handled(self):

        self.assertEqual(
            build_memory_evolution_instructions(None),
            "",
        )

        self.assertFalse(
            should_skip_memory_extraction(None)
        )
