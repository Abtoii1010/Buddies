from unittest.mock import patch

from django.test import TestCase
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser

from .models import CompanionMemory

from .memory_pipeline import (
    process_message_memory,
    build_memory_acknowledgement,
)


User = get_user_model()


class UnifiedMemoryPipelineTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="pipelineuser"
        )

    def remember(self, content):
        return CompanionMemory.objects.create(
            user=self.user,
            memory_type="interest",
            content=content,
        )

    def exists(self, content):
        return CompanionMemory.objects.filter(
            user=self.user,
            content=content,
        ).exists()

    def test_normal_message_extracts_memory(self):
        process_message_memory(
            self.user,
            "I like football",
        )
        self.assertTrue(self.exists("I like football"))

    def test_normal_message_has_no_acknowledgement(self):
        result = process_message_memory(
            self.user,
            "Hello",
        )
        self.assertIsNone(result["acknowledgement"])

    def test_correction_removes_old_memory(self):
        self.remember("I like football")

        result = process_message_memory(
            self.user,
            "I no longer like football",
        )

        self.assertFalse(self.exists("I like football"))
        self.assertIn("outdated", result["acknowledgement"])

    def test_replacement_updates_memory(self):
        self.remember("I like football")

        result = process_message_memory(
            self.user,
            "I used to like football but now I like basketball",
        )

        self.assertFalse(self.exists("I like football"))
        self.assertTrue(self.exists("I like basketball"))
        self.assertIn("replaced", result["acknowledgement"])

    def test_forgetting_removes_memory(self):
        self.remember("I like football")

        result = process_message_memory(
            self.user,
            "Forget that I like football",
        )

        self.assertFalse(self.exists("I like football"))
        self.assertIn("removed", result["acknowledgement"])

    def test_forgetting_preserves_chat_history_disclosure(self):
        self.remember("I like football")

        result = process_message_memory(
            self.user,
            "Forget that I like football",
        )

        self.assertIn("chat messages", result["acknowledgement"])

    def test_recognized_correction_skips_extraction(self):
        self.remember("I like football")

        with patch(
            "accounts.memory_pipeline.extract_memories_from_message"
        ) as extractor:

            process_message_memory(
                self.user,
                "I no longer like football",
            )

            extractor.assert_not_called()

    def test_missing_memory_skips_extraction(self):
        with patch(
            "accounts.memory_pipeline.extract_memories_from_message"
        ) as extractor:

            result = process_message_memory(
                self.user,
                "Forget that I like football",
            )

            extractor.assert_not_called()

        self.assertIn("couldn't find", result["acknowledgement"])

    def test_normal_extraction_called_once(self):
        with patch(
            "accounts.memory_pipeline.extract_memories_from_message",
            return_value=[],
        ) as extractor:

            process_message_memory(self.user, "Hello")

            extractor.assert_called_once()

    def test_privacy_request_preserved(self):
        process_message_memory(
            self.user,
            "Do not remember this. I like football",
        )

        self.assertFalse(self.exists("I like football"))

    def test_other_user_memory_protected(self):
        other = User.objects.create_user(
            username="otherpipelineuser"
        )

        memory = CompanionMemory.objects.create(
            user=other,
            memory_type="interest",
            content="I like football",
        )

        process_message_memory(
            self.user,
            "Forget that I like football",
        )

        self.assertTrue(
            CompanionMemory.objects.filter(
                pk=memory.pk
            ).exists()
        )

    def test_empty_message_ignored(self):
        result = process_message_memory(self.user, "")

        self.assertIsNone(result["acknowledgement"])
        self.assertEqual(result["memories_saved"], 0)

    def test_unauthenticated_user_ignored(self):
        result = process_message_memory(
            AnonymousUser(),
            "I like football",
        )

        self.assertIsNone(result["evolution"])

    def test_extraction_failure_handled(self):
        with patch(
            "accounts.memory_pipeline.extract_memories_from_message",
            side_effect=RuntimeError("Simulated failure"),
        ):

            result = process_message_memory(
                self.user,
                "Hello",
            )

        self.assertTrue(result["extraction_failed"])

    def test_failed_evolution_skips_extraction(self):
        with patch(
            "accounts.memory_pipeline.safely_apply_memory_evolution",
            return_value={
                "recognized": False,
                "status": "failed",
            },
        ):

            with patch(
                "accounts.memory_pipeline.extract_memories_from_message"
            ) as extractor:

                result = process_message_memory(
                    self.user,
                    "Forget that I like football",
                )

                extractor.assert_not_called()

        self.assertIn("couldn't verify", result["acknowledgement"])

    def test_failed_operation_does_not_claim_success(self):
        acknowledgement = build_memory_acknowledgement({
            "recognized": True,
            "action": "replace",
            "status": "replacement_failed",
        })

        self.assertIn("couldn't complete", acknowledgement)
