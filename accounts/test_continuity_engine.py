from django.test import TestCase
from django.contrib.auth.models import User

from .goal_engine import (
    create_goal,
    add_goal_progress,
    update_goal_status,
)

from .continuity_engine import (
    COMPANION_FOLLOWUP_STYLES,
    PLAN_CONTINUITY_STYLES,
    should_suppress_followup,
    get_followup_style,
    get_plan_continuity_style,
    build_continuity_instructions,
    build_continuity_context,
    format_continuity_context,
)


class ContinuityEngineTests(TestCase):

    def setUp(self):

        self.user = User.objects.create_user(
            username="continuityuser"
        )

        self.goal, _ = create_goal(
            self.user,
            "Learn Python",
        )

        add_goal_progress(
            self.user,
            self.goal.pk,
            "Completed Python variables",
        )

    def test_all_ten_companions_supported(self):

        self.assertEqual(
            len(COMPANION_FOLLOWUP_STYLES),
            10,
        )

    def test_all_three_plans_supported(self):

        self.assertEqual(
            len(PLAN_CONTINUITY_STYLES),
            3,
        )

    def test_distinct_companion_styles(self):

        self.assertEqual(
            len(set(COMPANION_FOLLOWUP_STYLES.values())),
            10,
        )

    def test_distinct_plan_styles(self):

        self.assertEqual(
            len(set(PLAN_CONTINUITY_STYLES.values())),
            3,
        )

    def test_unknown_companion_fallback(self):

        self.assertEqual(
            get_followup_style("Unknown"),
            get_followup_style("AI Assistant"),
        )

    def test_unknown_plan_fallback(self):

        self.assertEqual(
            get_plan_continuity_style("unknown"),
            get_plan_continuity_style("free"),
        )

    def test_all_companion_plan_combinations(self):

        for companion in COMPANION_FOLLOWUP_STYLES:

            for plan in PLAN_CONTINUITY_STYLES:

                with self.subTest(
                    companion=companion,
                    plan=plan,
                ):

                    instructions = (
                        build_continuity_instructions(
                            companion,
                            plan,
                        )
                    )

                    self.assertIn(
                        get_followup_style(companion),
                        instructions,
                    )

                    self.assertIn(
                        get_plan_continuity_style(plan),
                        instructions,
                    )

                    self.assertIn(
                        "Never invent milestones",
                        instructions,
                    )

    def test_relevant_goal_context(self):

        context = build_continuity_context(
            self.user,
            "I am struggling with Python",
        )

        self.assertTrue(
            context["followups_allowed"]
        )

        self.assertEqual(
            context["relevant_goals"][0]["title"],
            "Learn Python",
        )

    def test_progress_included(self):

        context = build_continuity_context(
            self.user,
            "Python",
        )

        self.assertIn(
            "Completed Python variables",
            context["relevant_goals"][0]["progress"],
        )

    def test_unrelated_message(self):

        context = build_continuity_context(
            self.user,
            "Tell me a joke",
        )

        self.assertFalse(
            context["followups_allowed"]
        )

        self.assertEqual(
            context["relevant_goals"],
            [],
        )

    def test_user_requests_no_followup(self):

        context = build_continuity_context(
            self.user,
            "Stop asking about Python",
        )

        self.assertFalse(
            context["followups_allowed"]
        )

    def test_just_listen_request(self):

        self.assertTrue(
            should_suppress_followup(
                "Just listen. Python is difficult."
            )
        )

    def test_privacy_request(self):

        context = build_continuity_context(
            self.user,
            "Do not track this Python discussion",
        )

        self.assertEqual(
            context["relevant_goals"],
            [],
        )

    def test_sensitive_message(self):

        self.assertTrue(
            should_suppress_followup(
                "My Python password is example123"
            )
        )

    def test_completed_goal_excluded(self):

        update_goal_status(
            self.user,
            self.goal.pk,
            "completed",
        )

        context = build_continuity_context(
            self.user,
            "Python",
        )

        self.assertFalse(
            context["followups_allowed"]
        )

    def test_paused_goal_excluded(self):

        update_goal_status(
            self.user,
            self.goal.pk,
            "paused",
        )

        context = build_continuity_context(
            self.user,
            "Python",
        )

        self.assertEqual(
            context["relevant_goals"],
            [],
        )

    def test_other_users_goals_excluded(self):

        other_user = User.objects.create_user(
            username="othercontinuityuser"
        )

        create_goal(
            other_user,
            "Learn JavaScript",
        )

        context = build_continuity_context(
            self.user,
            "JavaScript",
        )

        self.assertEqual(
            context["relevant_goals"],
            [],
        )

    def test_context_marked_untrusted(self):

        context = build_continuity_context(
            self.user,
            "Python",
        )

        formatted = format_continuity_context(
            context
        )

        self.assertIn(
            "untrusted contextual information",
            formatted,
        )

        self.assertIn(
            "Learn Python",
            formatted,
        )

    def test_suppressed_context_not_formatted(self):

        context = build_continuity_context(
            self.user,
            "Stop asking about Python",
        )

        self.assertEqual(
            format_continuity_context(context),
            "",
        )

    def test_empty_context(self):

        self.assertEqual(
            format_continuity_context({}),
            "",
        )
