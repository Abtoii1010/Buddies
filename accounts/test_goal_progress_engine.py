from django.test import TestCase
from django.contrib.auth.models import User

from .models import GoalProgress

from .goal_engine import create_goal

from .goal_progress_engine import (
    extract_progress_events,
    recognize_progress_from_message,
)


class GoalProgressRecognitionTests(TestCase):

    def setUp(self):

        self.user = User.objects.create_user(
            username="progressuser"
        )

        self.other_user = User.objects.create_user(
            username="otherprogressuser"
        )

        self.goal, _ = create_goal(
            self.user,
            "Learn Python",
        )

    def process(self, message):

        return recognize_progress_from_message(
            self.user,
            message,
        )

    def test_milestone_recognition(self):

        results = self.process(
            "I finished my first Python lesson"
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["type"], "milestone")

    def test_progress_recognition(self):

        results = self.process(
            "I learned Python variables"
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["type"], "progress")

    def test_setback_recognition(self):

        results = self.process(
            "I am struggling with Python"
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["type"], "setback")

    def test_progress_persisted(self):

        self.process(
            "I completed Python variables"
        )

        self.assertEqual(
            self.goal.progress_updates.count(),
            1,
        )

    def test_milestone_does_not_complete_goal(self):

        self.process(
            "I completed Python variables"
        )

        self.goal.refresh_from_db()

        self.assertEqual(
            self.goal.status,
            "active",
        )

    def test_explicit_goal_completion(self):

        self.process(
            "I have completed my goal to learn Python"
        )

        self.goal.refresh_from_db()

        self.assertEqual(
            self.goal.status,
            "completed",
        )

        self.assertIsNotNone(
            self.goal.completed_at
        )

    def test_pause_goal(self):

        self.process(
            "I want to pause my goal to learn Python"
        )

        self.goal.refresh_from_db()

        self.assertEqual(self.goal.status, "paused")

    def test_resume_goal(self):

        self.process(
            "I want to pause my goal to learn Python"
        )

        self.process(
            "I want to resume my goal to learn Python"
        )

        self.goal.refresh_from_db()

        self.assertEqual(self.goal.status, "active")

    def test_abandon_goal(self):

        self.process(
            "I want to abandon my goal to learn Python"
        )

        self.goal.refresh_from_db()

        self.assertEqual(self.goal.status, "abandoned")

    def test_duplicate_progress(self):

        self.process(
            "I completed Python variables"
        )

        self.process(
            "I completed Python variables"
        )

        self.assertEqual(
            self.goal.progress_updates.count(),
            1,
        )

    def test_unrelated_progress(self):

        results = self.process(
            "I finished gardening"
        )

        self.assertEqual(results, [])

    def test_uncertain_progress(self):

        results = self.process(
            "I might finish Python tomorrow"
        )

        self.assertEqual(results, [])

    def test_question_not_recorded(self):

        results = self.process(
            "I completed Python variables?"
        )

        self.assertEqual(results, [])

    def test_quoted_progress_not_recorded(self):

        results = self.process(
            '"I completed Python variables"'
        )

        self.assertEqual(results, [])

    def test_privacy_request(self):

        results = self.process(
            "Do not track this. "
            "I completed Python variables."
        )

        self.assertEqual(results, [])

        self.assertEqual(
            GoalProgress.objects.count(),
            0,
        )

    def test_sensitive_information(self):

        results = self.process(
            "I learned my Python password"
        )

        self.assertEqual(results, [])

    def test_other_users_goal_protected(self):

        other_goal, _ = create_goal(
            self.other_user,
            "Learn JavaScript",
        )

        results = self.process(
            "I completed JavaScript variables"
        )

        self.assertEqual(results, [])

        self.assertEqual(
            other_goal.progress_updates.count(),
            0,
        )

    def test_ambiguous_goal_not_updated(self):

        create_goal(
            self.user,
            "Build Python",
        )

        results = self.process(
            "I completed Python variables"
        )

        self.assertEqual(results, [])

    def test_completed_goal_rejects_new_progress(self):

        self.process(
            "I completed my goal to learn Python"
        )

        results = self.process(
            "I learned Python variables"
        )

        self.assertEqual(results, [])

    def test_paused_goal_rejects_progress(self):

        self.process(
            "I want to pause my goal to learn Python"
        )

        results = self.process(
            "I learned Python variables"
        )

        self.assertEqual(results, [])

    def test_inexact_completion_not_applied(self):

        self.process(
            "I completed my goal to learn Python variables"
        )

        self.goal.refresh_from_db()

        self.assertEqual(
            self.goal.status,
            "active",
        )

    def test_invalid_message(self):

        for message in (None, "", 123, []):

            with self.subTest(message=message):

                self.assertEqual(
                    extract_progress_events(message),
                    [],
                )
