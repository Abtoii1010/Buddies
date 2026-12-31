from django.test import SimpleTestCase

from .memory_evolution import (
    can_process_evolution,
    extract_memory_evolution,
)


class MemoryEvolutionTests(SimpleTestCase):

    def test_interest_invalidation(self):

        result = extract_memory_evolution(
            "I no longer like football"
        )

        self.assertEqual(result["action"], "invalidate")
        self.assertEqual(result["memory_type"], "interest")
        self.assertEqual(result["old_content"], "I like football")

    def test_interest_anymore(self):

        result = extract_memory_evolution(
            "I don't like football anymore"
        )

        self.assertEqual(result["action"], "invalidate")
        self.assertEqual(result["old_content"], "I like football")

    def test_activity_invalidation(self):

        result = extract_memory_evolution(
            "I no longer enjoy cooking"
        )

        self.assertEqual(result["old_content"], "I enjoy cooking")

    def test_activity_anymore(self):

        result = extract_memory_evolution(
            "I don't enjoy cooking anymore"
        )

        self.assertEqual(result["action"], "invalidate")

    def test_preference_replacement(self):

        result = extract_memory_evolution(
            "I used to prefer short answers, but now I prefer detailed answers"
        )

        self.assertEqual(result["action"], "replace")
        self.assertEqual(result["memory_type"], "preference")

        self.assertEqual(
            result["old_content"],
            "I prefer short answers",
        )

        self.assertEqual(
            result["new_content"],
            "I prefer detailed answers",
        )

    def test_interest_replacement(self):

        result = extract_memory_evolution(
            "I used to like football but now I like basketball"
        )

        self.assertEqual(result["action"], "replace")
        self.assertEqual(result["new_content"], "I like basketball")

    def test_location_replacement(self):

        result = extract_memory_evolution(
            "I used to live in Lagos but now I live in Abuja"
        )

        self.assertEqual(result["action"], "replace")
        self.assertEqual(result["new_content"], "I live in Abuja")

    def test_targeted_forgetting(self):

        result = extract_memory_evolution(
            "Forget that I enjoy cooking"
        )

        self.assertEqual(result["action"], "forget")
        self.assertEqual(result["old_content"], "i enjoy cooking")

    def test_forget_about(self):

        result = extract_memory_evolution(
            "Forget about football"
        )

        self.assertEqual(result["action"], "forget")

    def test_stop_remembering(self):

        result = extract_memory_evolution(
            "Stop remembering that I like football"
        )

        self.assertEqual(result["action"], "forget")

    def test_remove_memory(self):

        result = extract_memory_evolution(
            "Remove the memory that I like football"
        )

        self.assertEqual(result["action"], "forget")

    def test_question_ignored(self):

        self.assertIsNone(
            extract_memory_evolution(
                "What if I no longer like football?"
            )
        )

    def test_uncertainty_ignored(self):

        self.assertIsNone(
            extract_memory_evolution(
                "Maybe I no longer like football"
            )
        )

    def test_hypothetical_ignored(self):

        self.assertIsNone(
            extract_memory_evolution(
                "Pretend I no longer like football"
            )
        )

    def test_quoted_statement_ignored(self):

        self.assertIsNone(
            extract_memory_evolution(
                '"I no longer like football"'
            )
        )

    def test_privacy_request_ignored(self):

        self.assertIsNone(
            extract_memory_evolution(
                "Do not save this. I no longer like football"
            )
        )

    def test_regular_conversation_ignored(self):

        self.assertIsNone(
            extract_memory_evolution(
                "How was your day?"
            )
        )

    def test_empty_message_ignored(self):

        self.assertFalse(
            can_process_evolution("")
        )

    def test_invalid_type_ignored(self):

        self.assertFalse(
            can_process_evolution(None)
        )

    def test_excessive_length_ignored(self):

        self.assertFalse(
            can_process_evolution("a" * 1001)
        )

    def test_identical_replacement_ignored(self):

        self.assertIsNone(
            extract_memory_evolution(
                "I used to like football but now I like football"
            )
        )

    def test_multiple_statements_ignored(self):

        self.assertIsNone(
            extract_memory_evolution(
                "I no longer like football. I enjoy cooking"
            )
        )

    def test_trailing_punctuation_supported(self):

        result = extract_memory_evolution(
            "I no longer like football."
        )

        self.assertEqual(result["action"], "invalidate")

    def test_third_person_statement_ignored(self):

        self.assertIsNone(
            extract_memory_evolution(
                "My brother no longer likes football"
            )
        )
