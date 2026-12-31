import json

from django.test import TestCase, Client
from django.contrib.auth.models import User

from .models import CompanionGoal, GoalProgress

from .goal_engine import create_goal, add_goal_progress

from .goal_preferences import get_goal_preferences

from .goal_integration import (
    process_goal_activity,
    prepare_goal_intelligence,
)


class GoalSecurityTests(TestCase):

    BASE = "/api/accounts/goals/"

    def setUp(self):

        self.user = User.objects.create_user(
            username="goalsecurityuser"
        )

        self.other_user = User.objects.create_user(
            username="othergoalsecurityuser"
        )

        self.client.force_login(self.user)

    def post(self, endpoint, data):

        return self.client.post(
            self.BASE + endpoint,
            data=json.dumps(data),
            content_type="application/json",
        )

    def process(self, message):

        return process_goal_activity(
            self.user,
            message,
            "Motivator",
        )

    def prepare(self, message):

        return prepare_goal_intelligence(
            self.user,
            message,
            "Motivator",
            "free",
        )

    def enable_preferences(
        self,
        tracking=True,
        followups=True,
    ):

        preferences = get_goal_preferences(self.user)

        preferences.automatic_tracking = tracking
        preferences.contextual_followups = followups

        preferences.save()

    def test_tracking_disabled_by_default(self):

        preferences = get_goal_preferences(self.user)

        self.assertFalse(
            preferences.automatic_tracking
        )

    def test_followups_disabled_by_default(self):

        preferences = get_goal_preferences(self.user)

        self.assertFalse(
            preferences.contextual_followups
        )

    def test_disabled_tracking_prevents_goal_creation(self):

        result = self.process(
            "I want to learn Python"
        )

        self.assertEqual(
            result["recognized_goals"], []
        )

        self.assertEqual(
            CompanionGoal.objects.count(), 0
        )

    def test_enabled_tracking_creates_goal(self):

        self.enable_preferences()

        self.process("I want to learn Python")

        self.assertEqual(
            CompanionGoal.objects.count(), 1
        )

    def test_disabled_tracking_prevents_progress(self):

        create_goal(self.user, "Learn Python")

        self.process(
            "I completed Python variables"
        )

        self.assertEqual(
            GoalProgress.objects.count(), 0
        )

    def test_enabled_tracking_records_progress(self):

        self.enable_preferences()

        create_goal(self.user, "Learn Python")

        self.process(
            "I completed Python variables"
        )

        self.assertEqual(
            GoalProgress.objects.count(), 1
        )

    def test_disabled_followups_prevent_retrieval(self):

        create_goal(self.user, "Learn Python")

        context = self.prepare("Python")

        self.assertEqual(context["context"], "")
        self.assertEqual(context["goals_used"], 0)

    def test_enabled_followups_allow_retrieval(self):

        self.enable_preferences(
            tracking=False,
            followups=True,
        )

        create_goal(self.user, "Learn Python")

        context = self.prepare("Python")

        self.assertEqual(context["goals_used"], 1)

    def test_tracking_and_followups_independent(self):

        self.enable_preferences(
            tracking=True,
            followups=False,
        )

        self.process("I want to learn Python")

        self.assertEqual(
            CompanionGoal.objects.count(), 1
        )

        self.assertEqual(
            self.prepare("Python")["goals_used"], 0
        )

    def test_manual_goal_creation_without_consent(self):

        response = self.post(
            "",
            {"title": "Learn Python"},
        )

        self.assertEqual(response.status_code, 201)

    def test_preferences_api_defaults(self):

        response = self.client.get(
            self.BASE + "preferences/"
        )

        self.assertEqual(response.status_code, 200)

        preferences = response.json()["preferences"]

        self.assertFalse(
            preferences["automaticTracking"]
        )

        self.assertFalse(
            preferences["contextualFollowups"]
        )

    def test_preferences_api_update(self):

        response = self.post(
            "preferences/",
            {
                "automaticTracking": True,
                "contextualFollowups": True,
            },
        )

        self.assertEqual(response.status_code, 200)

        preferences = get_goal_preferences(self.user)

        self.assertTrue(
            preferences.automatic_tracking
        )

        self.assertTrue(
            preferences.contextual_followups
        )

    def test_invalid_preference_type_rejected(self):

        response = self.post(
            "preferences/",
            {"automaticTracking": "true"},
        )

        self.assertEqual(response.status_code, 400)

        self.assertFalse(
            get_goal_preferences(
                self.user
            ).automatic_tracking
        )

    def test_preferences_update_is_not_partial_on_error(self):

        response = self.post(
            "preferences/",
            {
                "automaticTracking": True,
                "contextualFollowups": "invalid",
            },
        )

        self.assertEqual(response.status_code, 400)

        self.assertFalse(
            get_goal_preferences(
                self.user
            ).automatic_tracking
        )

    def test_unauthenticated_list_rejected(self):

        self.client.logout()

        response = self.client.get(self.BASE)

        self.assertEqual(response.status_code, 401)

    def test_unauthenticated_create_rejected(self):

        self.client.logout()

        response = self.post(
            "",
            {"title": "Learn Python"},
        )

        self.assertEqual(response.status_code, 401)

    def test_unauthenticated_preferences_rejected(self):

        self.client.logout()

        response = self.client.get(
            self.BASE + "preferences/"
        )

        self.assertEqual(response.status_code, 401)

    def test_goal_list_is_user_specific(self):

        create_goal(self.user, "Learn Python")

        create_goal(
            self.other_user,
            "Learn JavaScript",
        )

        response = self.client.get(self.BASE)

        goals = response.json()["goals"]

        self.assertEqual(len(goals), 1)

        self.assertEqual(
            goals[0]["title"],
            "Learn Python",
        )

    def test_other_users_goal_detail_rejected(self):

        goal, _ = create_goal(
            self.other_user,
            "Learn Python",
        )

        response = self.client.get(
            self.BASE + f"{goal.pk}/"
        )

        self.assertEqual(response.status_code, 404)

    def test_other_users_progress_rejected(self):

        goal, _ = create_goal(
            self.other_user,
            "Learn Python",
        )

        response = self.post(
            f"{goal.pk}/progress/",
            {"content": "Completed Python variables"},
        )

        self.assertEqual(response.status_code, 404)

    def test_other_users_status_update_rejected(self):

        goal, _ = create_goal(
            self.other_user,
            "Learn Python",
        )

        response = self.post(
            f"{goal.pk}/status/",
            {"status": "completed"},
        )

        self.assertEqual(response.status_code, 404)

        goal.refresh_from_db()

        self.assertEqual(goal.status, "active")

    def test_other_users_delete_rejected(self):

        goal, _ = create_goal(
            self.other_user,
            "Learn Python",
        )

        response = self.post(
            f"{goal.pk}/delete/",
            {},
        )

        self.assertEqual(response.status_code, 404)

        self.assertTrue(
            CompanionGoal.objects.filter(
                pk=goal.pk
            ).exists()
        )

    def test_invalid_goal_title_rejected(self):

        response = self.post(
            "",
            {"title": 123},
        )

        self.assertEqual(response.status_code, 400)

    def test_invalid_status_rejected(self):

        goal, _ = create_goal(
            self.user,
            "Learn Python",
        )

        response = self.post(
            f"{goal.pk}/status/",
            {"status": "invalid"},
        )

        self.assertEqual(response.status_code, 400)

    def test_delete_removes_goal_progress(self):

        goal, _ = create_goal(
            self.user,
            "Learn Python",
        )

        add_goal_progress(
            self.user,
            goal.pk,
            "Completed Python variables",
        )

        response = self.post(
            f"{goal.pk}/delete/",
            {},
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            GoalProgress.objects.count(), 0
        )

    def test_deleted_goal_not_retrieved(self):

        self.enable_preferences()

        goal, _ = create_goal(
            self.user,
            "Learn Python",
        )

        self.post(f"{goal.pk}/delete/", {})

        self.assertEqual(
            self.prepare("Python")["goals_used"], 0
        )

    def test_clear_requires_confirmation(self):

        create_goal(self.user, "Learn Python")

        response = self.post("clear/", {})

        self.assertEqual(response.status_code, 400)

        self.assertEqual(
            CompanionGoal.objects.count(), 1
        )

    def test_clear_preserves_other_users_goals(self):

        create_goal(self.user, "Learn Python")

        create_goal(
            self.other_user,
            "Learn JavaScript",
        )

        response = self.post(
            "clear/",
            {"confirm": True},
        )

        self.assertEqual(response.status_code, 200)

        self.assertFalse(
            CompanionGoal.objects.filter(
                user=self.user
            ).exists()
        )

        self.assertTrue(
            CompanionGoal.objects.filter(
                user=self.other_user
            ).exists()
        )

    def test_malformed_json_rejected(self):

        response = self.client.post(
            self.BASE,
            data="{invalid",
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)

    def test_csrf_protection(self):

        client = Client(enforce_csrf_checks=True)

        client.force_login(self.user)

        response = client.post(
            self.BASE,
            data=json.dumps(
                {"title": "Learn Python"}
            ),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 403)

    def test_delete_rejects_get_request(self):

        goal, _ = create_goal(
            self.user,
            "Learn Python",
        )

        response = self.client.get(
            self.BASE + f"{goal.pk}/delete/"
        )

        self.assertEqual(response.status_code, 405)

    def test_disabling_tracking_preserves_existing_goals(self):

        self.enable_preferences()

        self.process("I want to learn Python")

        self.post(
            "preferences/",
            {"automaticTracking": False},
        )

        self.process("I want to learn JavaScript")

        self.assertEqual(
            CompanionGoal.objects.count(), 1
        )
