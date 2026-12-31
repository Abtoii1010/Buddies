from django.test import TestCase
from django.contrib.auth.models import User

from .models import CompanionGoal, GoalProgress

from .goal_engine import (
    create_goal,
    get_goal,
    list_goals,
    add_goal_progress,
    update_goal_status,
    delete_goal,
    clear_goals,
    get_relevant_goals,
    build_goal_context,
)


class GoalEngineTests(TestCase):

    def setUp(self):

        self.user = User.objects.create_user(
            username="goaluser"
        )

        self.other_user = User.objects.create_user(
            username="othergoaluser"
        )

    def make_goal(self, title="Learn Python"):

        goal, created = create_goal(
            user=self.user,
            title=title,
            companion_type="Motivator",
        )

        return goal

    # ======================================
    # GOAL CREATION
    # ======================================

    def test_create_goal(self):

        goal, created = create_goal(
            self.user,
            "Learn Python",
        )

        self.assertTrue(created)
        self.assertEqual(goal.title, "Learn Python")
        self.assertEqual(goal.status, "active")
        self.assertEqual(goal.user, self.user)

    def test_duplicate_goal_prevention(self):

        first, _ = create_goal(
            self.user,
            "Learn Python",
        )

        second, created = create_goal(
            self.user,
            "  learn PYTHON  ",
        )

        self.assertFalse(created)
        self.assertEqual(first.pk, second.pk)
        self.assertEqual(
            CompanionGoal.objects.count(),
            1,
        )

    def test_same_goal_for_different_users(self):

        first = self.make_goal()

        second, created = create_goal(
            self.other_user,
            "Learn Python",
        )

        self.assertTrue(created)
        self.assertNotEqual(first.pk, second.pk)

    def test_empty_goal_rejected(self):

        with self.assertRaises(ValueError):
            create_goal(self.user, " ")

    def test_long_goal_rejected(self):

        with self.assertRaises(ValueError):
            create_goal(self.user, "a" * 201)

    # ======================================
    # PRIVACY
    # ======================================

    def test_sensitive_goal_rejected(self):

        with self.assertRaises(ValueError):

            create_goal(
                self.user,
                "Remember my password",
            )

    def test_privacy_request_rejected(self):

        with self.assertRaises(ValueError):

            create_goal(
                self.user,
                "Do not remember this goal",
            )

    def test_sensitive_description_rejected(self):

        with self.assertRaises(ValueError):

            create_goal(
                self.user,
                "Learn Python",
                description="My password is example123",
            )

    def test_sensitive_progress_rejected(self):

        goal = self.make_goal()

        with self.assertRaises(ValueError):

            add_goal_progress(
                self.user,
                goal.pk,
                "My password is example123",
            )

        self.assertEqual(
            GoalProgress.objects.count(),
            0,
        )

    # ======================================
    # USER OWNERSHIP
    # ======================================

    def test_user_cannot_read_another_users_goal(self):

        goal = self.make_goal()

        self.assertIsNone(
            get_goal(self.other_user, goal.pk)
        )

    def test_user_cannot_update_another_users_goal(self):

        goal = self.make_goal()

        with self.assertRaises(
            CompanionGoal.DoesNotExist
        ):

            update_goal_status(
                self.other_user,
                goal.pk,
                "completed",
            )

    def test_user_cannot_add_progress_to_another_goal(self):

        goal = self.make_goal()

        with self.assertRaises(
            CompanionGoal.DoesNotExist
        ):

            add_goal_progress(
                self.other_user,
                goal.pk,
                "Completed variables",
            )

    def test_user_cannot_delete_another_users_goal(self):

        goal = self.make_goal()

        self.assertFalse(
            delete_goal(
                self.other_user,
                goal.pk,
            )
        )

        self.assertTrue(
            CompanionGoal.objects.filter(
                pk=goal.pk
            ).exists()
        )

    # ======================================
    # PROGRESS TRACKING
    # ======================================

    def test_add_progress(self):

        goal = self.make_goal()

        progress = add_goal_progress(
            self.user,
            goal.pk,
            "Completed Python variables",
        )

        self.assertEqual(progress.goal, goal)

        self.assertEqual(
            progress.content,
            "Completed Python variables",
        )

    def test_duplicate_progress_prevention(self):

        goal = self.make_goal()

        first = add_goal_progress(
            self.user,
            goal.pk,
            "Completed variables",
        )

        second = add_goal_progress(
            self.user,
            goal.pk,
            "completed VARIABLES",
        )

        self.assertEqual(first.pk, second.pk)

        self.assertEqual(
            goal.progress_updates.count(),
            1,
        )

    # ======================================
    # GOAL LIFECYCLE
    # ======================================

    def test_complete_goal(self):

        goal = self.make_goal()

        update_goal_status(
            self.user,
            goal.pk,
            "completed",
        )

        goal.refresh_from_db()

        self.assertEqual(
            goal.status,
            "completed",
        )

        self.assertIsNotNone(
            goal.completed_at
        )

    def test_pause_goal(self):

        goal = self.make_goal()

        update_goal_status(
            self.user,
            goal.pk,
            "paused",
        )

        goal.refresh_from_db()

        self.assertEqual(goal.status, "paused")

    def test_resume_goal(self):

        goal = self.make_goal()

        update_goal_status(
            self.user,
            goal.pk,
            "paused",
        )

        update_goal_status(
            self.user,
            goal.pk,
            "active",
        )

        goal.refresh_from_db()

        self.assertEqual(goal.status, "active")

    def test_abandon_goal(self):

        goal = self.make_goal()

        update_goal_status(
            self.user,
            goal.pk,
            "abandoned",
        )

        goal.refresh_from_db()

        self.assertEqual(
            goal.status,
            "abandoned",
        )

    def test_invalid_status_rejected(self):

        goal = self.make_goal()

        with self.assertRaises(ValueError):

            update_goal_status(
                self.user,
                goal.pk,
                "unknown",
            )

    def test_completed_goal_rejects_progress(self):

        goal = self.make_goal()

        update_goal_status(
            self.user,
            goal.pk,
            "completed",
        )

        with self.assertRaises(ValueError):

            add_goal_progress(
                self.user,
                goal.pk,
                "Additional progress",
            )

    # ======================================
    # CONTEXTUAL INTELLIGENCE
    # ======================================

    def test_relevant_goal_retrieval(self):

        python_goal = self.make_goal(
            "Learn Python"
        )

        self.make_goal("Start gardening")

        goals = get_relevant_goals(
            self.user,
            "I am struggling with Python",
        )

        self.assertIn(python_goal, goals)
        self.assertEqual(len(goals), 1)

    def test_unrelated_goals_not_retrieved(self):

        self.make_goal("Learn Python")

        goals = get_relevant_goals(
            self.user,
            "Tell me a joke",
        )

        self.assertEqual(goals, [])

    def test_completed_goals_not_retrieved(self):

        goal = self.make_goal()

        update_goal_status(
            self.user,
            goal.pk,
            "completed",
        )

        goals = get_relevant_goals(
            self.user,
            "Python",
        )

        self.assertEqual(goals, [])

    def test_context_excludes_other_users(self):

        create_goal(
            self.other_user,
            "Learn Python",
        )

        context = build_goal_context(
            self.user,
            "Python",
        )

        self.assertEqual(context, [])

    def test_explicit_goal_recall(self):

        self.make_goal("Learn Python")
        self.make_goal("Build a business")

        goals = get_relevant_goals(
            self.user,
            "What are my goals?",
        )

        self.assertEqual(len(goals), 2)

    # ======================================
    # SUBSCRIPTION INTELLIGENCE
    # ======================================

    def test_subscription_goal_limits(self):

        for number in range(12):

            self.make_goal(
                f"Project goal {number}"
            )

        expected = {
            "free": 2,
            "standard": 5,
            "premium": 10,
        }

        for plan, limit in expected.items():

            with self.subTest(plan=plan):

                goals = get_relevant_goals(
                    self.user,
                    "What are my goals?",
                    plan=plan,
                )

                self.assertEqual(
                    len(goals),
                    limit,
                )

    def test_subscription_progress_limits(self):

        goal = self.make_goal()

        for number in range(6):

            add_goal_progress(
                self.user,
                goal.pk,
                f"Completed Python lesson {number}",
            )

        expected = {
            "free": 1,
            "standard": 3,
            "premium": 5,
        }

        for plan, limit in expected.items():

            with self.subTest(plan=plan):

                context = build_goal_context(
                    self.user,
                    "Python",
                    plan=plan,
                )

                self.assertEqual(
                    len(context[0]["progress"]),
                    limit,
                )

    # ======================================
    # DELETION AND PRIVACY CONTROL
    # ======================================

    def test_delete_goal_removes_progress(self):

        goal = self.make_goal()

        add_goal_progress(
            self.user,
            goal.pk,
            "Completed lesson one",
        )

        self.assertTrue(
            delete_goal(self.user, goal.pk)
        )

        self.assertEqual(
            CompanionGoal.objects.count(),
            0,
        )

        self.assertEqual(
            GoalProgress.objects.count(),
            0,
        )

    def test_clear_goals_preserves_other_users(self):

        self.make_goal("Learn Python")
        self.make_goal("Learn JavaScript")

        create_goal(
            self.other_user,
            "Build a business",
        )

        count = clear_goals(self.user)

        self.assertEqual(count, 2)

        self.assertEqual(
            CompanionGoal.objects.filter(
                user=self.user
            ).count(),
            0,
        )

        self.assertEqual(
            CompanionGoal.objects.filter(
                user=self.other_user
            ).count(),
            1,
        )

    def test_list_goals_by_status(self):

        first = self.make_goal("Learn Python")
        self.make_goal("Learn JavaScript")

        update_goal_status(
            self.user,
            first.pk,
            "completed",
        )

        self.assertEqual(
            list_goals(
                self.user,
                status="completed",
            ).count(),
            1,
        )
