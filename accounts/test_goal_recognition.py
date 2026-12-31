from django.test import TestCase
from django.contrib.auth.models import User

from .models import CompanionGoal

from .goal_recognition import (
    extract_goal_candidates,
    recognize_goals_from_message,
)

from .goal_engine import update_goal_status


class GoalRecognitionTests(TestCase):

    def setUp(self):

        self.user = User.objects.create_user(
            username="recognitionuser"
        )

    def test_learning_goal(self):

        self.assertEqual(
            extract_goal_candidates(
                "I want to learn Python"
            ),
            ["Learn Python"],
        )

    def test_explicit_goal(self):

        self.assertEqual(
            extract_goal_candidates(
                "My goal is to start a business"
            ),
            ["Start a business"],
        )

    def test_career_goal(self):

        self.assertEqual(
            extract_goal_candidates(
                "I plan to become a software engineer"
            ),
            ["Become a software engineer"],
        )

    def test_existing_learning_goal(self):

        self.assertEqual(
            extract_goal_candidates(
                "I am learning graphic design"
            ),
            ["Learn graphic design"],
        )

    def test_dream_goal(self):

        self.assertEqual(
            extract_goal_candidates(
                "My dream is to own a house"
            ),
            ["Own a house"],
        )

    def test_business_goal(self):

        self.assertEqual(
            extract_goal_candidates(
                "I want to build a business"
            ),
            ["Build a business"],
        )

    def test_multiple_goals(self):

        self.assertEqual(
            extract_goal_candidates(
                "I want to learn Python. "
                "I want to start a business."
            ),
            [
                "Learn Python",
                "Start a business",
            ],
        )

    def test_duplicate_candidates(self):

        self.assertEqual(
            extract_goal_candidates(
                "I want to learn Python. "
                "I am learning Python."
            ),
            ["Learn Python"],
        )

    def test_maximum_goals_per_message(self):

        goals = extract_goal_candidates(
            "I want to learn Python. "
            "I want to learn JavaScript. "
            "I want to learn French. "
            "I want to learn Spanish."
        )

        self.assertEqual(len(goals), 3)

    def test_casual_message(self):

        self.assertEqual(
            extract_goal_candidates(
                "Tell me a joke"
            ),
            [],
        )

    def test_question_not_saved(self):

        self.assertEqual(
            extract_goal_candidates(
                "I want to learn Python?"
            ),
            [],
        )

    def test_uncertain_goal(self):

        self.assertEqual(
            extract_goal_candidates(
                "I want to learn Python someday"
            ),
            [],
        )

    def test_negated_goal(self):

        self.assertEqual(
            extract_goal_candidates(
                "I want to learn Python, but not anymore"
            ),
            [],
        )

    def test_joke_not_saved(self):

        self.assertEqual(
            extract_goal_candidates(
                "I want to learn Python. Just kidding."
            ),
            [],
        )

    def test_privacy_request(self):

        self.assertEqual(
            extract_goal_candidates(
                "Don't remember this. "
                "I want to learn Python."
            ),
            [],
        )

    def test_sensitive_information(self):

        self.assertEqual(
            extract_goal_candidates(
                "My goal is to remember my password"
            ),
            [],
        )

    def test_quoted_goal(self):

        self.assertEqual(
            extract_goal_candidates(
                '"I want to learn Python"'
            ),
            [],
        )

    def test_invalid_message(self):

        for message in (None, 123, "", []):

            with self.subTest(message=message):

                self.assertEqual(
                    extract_goal_candidates(message),
                    [],
                )

    def test_save_recognized_goal(self):

        results = recognize_goals_from_message(
            self.user,
            "I want to learn Python",
            companion_type="Motivator",
        )

        self.assertEqual(len(results), 1)
        self.assertTrue(results[0]["created"])

        goal = CompanionGoal.objects.get(
            user=self.user
        )

        self.assertEqual(goal.title, "Learn Python")
        self.assertEqual(goal.companion_type, "Motivator")

    def test_existing_goal_not_duplicated(self):

        recognize_goals_from_message(
            self.user,
            "I want to learn Python",
        )

        results = recognize_goals_from_message(
            self.user,
            "I am learning Python",
        )

        self.assertFalse(results[0]["created"])

        self.assertEqual(
            CompanionGoal.objects.count(),
            1,
        )

    def test_completed_goal_not_automatically_reopened(self):

        results = recognize_goals_from_message(
            self.user,
            "I want to learn Python",
        )

        goal_id = results[0]["goal_id"]

        update_goal_status(
            self.user,
            goal_id,
            "completed",
        )

        results = recognize_goals_from_message(
            self.user,
            "I want to learn Python",
        )

        self.assertFalse(results[0]["created"])

        self.assertEqual(
            results[0]["status"],
            "completed",
        )

    def test_privacy_request_creates_no_goals(self):

        results = recognize_goals_from_message(
            self.user,
            "Do not track this. I want to learn Python.",
        )

        self.assertEqual(results, [])

        self.assertEqual(
            CompanionGoal.objects.count(),
            0,
        )
