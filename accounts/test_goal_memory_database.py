from django.test import TestCase
from django.contrib.auth.models import User

from .models import CompanionMemory

from .memory_engine import (
    save_memory,
    extract_memories_from_message,
    get_relevant_memories,
)


class GoalMemoryDatabaseTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="memorydatabaseuser"
        )

    def test_direct_goal_storage_blocked(self):

        result = save_memory(
            user=self.user,
            memory_type="goal",
            content="I want to learn Python",
        )

        self.assertIsNone(result)

        self.assertFalse(
            CompanionMemory.objects.filter(
                user=self.user,
                memory_type="goal",
            ).exists()
        )

    def test_extraction_does_not_persist_goal(self):

        extract_memories_from_message(
            self.user,
            "I want to learn Python",
        )

        self.assertFalse(
            CompanionMemory.objects.filter(
                user=self.user,
                memory_type="goal",
            ).exists()
        )

    def test_regular_memory_still_persisted(self):

        extract_memories_from_message(
            self.user,
            "I like football",
        )

        self.assertTrue(
            CompanionMemory.objects.filter(
                user=self.user,
            ).exists()
        )

    def test_tracking_privacy_blocks_memory_storage(self):

        extract_memories_from_message(
            self.user,
            "Do not track this. I like football.",
        )

        self.assertFalse(
            CompanionMemory.objects.filter(
                user=self.user,
            ).exists()
        )

    def test_recording_privacy_blocks_memory_storage(self):

        extract_memories_from_message(
            self.user,
            "Do not record this. I like football.",
        )

        self.assertFalse(
            CompanionMemory.objects.filter(
                user=self.user,
            ).exists()
        )

    def test_historical_goal_not_retrieved(self):

        CompanionMemory.objects.create(
            user=self.user,
            memory_type="goal",
            content="I want to learn Python",
        )

        memories = get_relevant_memories(
            self.user,
            "Python",
        )

        self.assertFalse(
            any(
                memory.memory_type == "goal"
                for memory in memories
            )
        )

        self.assertTrue(
            CompanionMemory.objects.filter(
                user=self.user,
                memory_type="goal",
            ).exists()
        )
