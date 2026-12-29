import json

from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth.models import User
from django.http import Http404
from django.test import TestCase, RequestFactory, override_settings
from django.utils import timezone

from .models import Profile, Conversation, Message

from .subscription_engine import (
    get_effective_plan,
    get_accessible_companions,
    get_locked_companions,
    get_subscription_capabilities,
    can_access_companion,
    can_add_companion,
)

from .views import (
    initialize_companions,
    save_profile,
    current_user,
    add_companion,
    switch_companion,
    remove_companion,
    replace_companion,
    update_companion_settings,
    create_conversation,
    get_conversations,
    get_messages,
    send_message,
    delete_conversation,
)


class SubscriptionSecurityTests(TestCase):

    def setUp(self):

        self.factory = RequestFactory()

        self.user = User.objects.create_user(
            username="subscription_security_user",
            email="subscription-security@example.com",
            password="TestPassword123!",
        )

        self.profile, _ = Profile.objects.get_or_create(
            user=self.user
        )

        self.companions = [
            "Male Friend",
            "Female Friend",
            "Mother Figure",
            "Father Figure",
            "AI Assistant",
        ]

        self.profile.selected_companions = (
            self.companions.copy()
        )

        self.profile.active_companion = "AI Assistant"

        self.profile.companion_settings = {}

        self.profile.usage_date = timezone.localdate()

        self.profile.messages_used = 0

        self.profile.companion_replacement_month = (
            timezone.localdate().replace(day=1)
        )

        self.profile.companion_replacements_used = 0

        self.profile.save()

        self.set_plan("premium")


    # ==========================================
    # TEST HELPERS
    # ==========================================

    def set_plan(self, plan, expired=False):

        self.profile.refresh_from_db()

        self.profile.plan = plan

        self.profile.subscription_status = (
            "free" if plan == "free" else "active"
        )

        self.profile.subscription_expires_at = (
            None
            if plan == "free"
            else timezone.now() + timedelta(
                days=-1 if expired else 30
            )
        )

        self.profile.save()

        initialize_companions(self.profile)

        self.profile.refresh_from_db()


    def post(self, view, data=None, *args):

        request = self.factory.post(
            "/test/",
            data=json.dumps(data or {}),
            content_type="application/json",
        )

        request.user = self.user

        # These tests focus on authorization and
        # business rules, not CSRF middleware.

        request._dont_enforce_csrf_checks = True

        return view(request, *args)


    def get(self, view, *args):

        request = self.factory.get("/test/")

        request.user = self.user

        return view(request, *args)


    def response_data(self, response):

        return json.loads(response.content)


    def create_test_conversation(
        self,
        companion=None,
        user=None,
    ):

        return Conversation.objects.create(
            user=user or self.user,
            companion=(
                companion
                or self.profile.active_companion
            ),
        )


    # ==========================================
    # PLAN ENTITLEMENTS
    # ==========================================

    def test_free_plan_entitlements(self):

        self.set_plan("free")

        capabilities = get_subscription_capabilities(
            self.profile
        )

        self.assertEqual(capabilities["plan"], "free")

        self.assertEqual(
            capabilities["companionLimit"], 1
        )

        self.assertEqual(
            capabilities["dailyMessageLimit"], 40
        )

        self.assertEqual(
            capabilities["monthlyVoiceLimit"], 0
        )

        self.assertEqual(
            capabilities["intelligence"]["intelligenceName"],
            "Essential",
        )


    def test_standard_plan_entitlements(self):

        self.set_plan("standard")

        capabilities = get_subscription_capabilities(
            self.profile
        )

        self.assertEqual(
            capabilities["companionLimit"], 3
        )

        self.assertEqual(
            capabilities["dailyMessageLimit"], 100
        )

        self.assertEqual(
            capabilities["monthlyVoiceLimit"], 20
        )

        self.assertEqual(
            capabilities["intelligence"]["intelligenceName"],
            "Advanced",
        )


    def test_premium_plan_entitlements(self):

        capabilities = get_subscription_capabilities(
            self.profile
        )

        self.assertEqual(
            capabilities["companionLimit"], 10
        )

        self.assertEqual(
            capabilities["dailyMessageLimit"], 250
        )

        self.assertEqual(
            capabilities["monthlyVoiceLimit"], 60
        )

        self.assertTrue(
            capabilities["unlimitedReplacements"]
        )

        self.assertEqual(
            capabilities["intelligence"]["intelligenceName"],
            "Expert",
        )


    # ==========================================
    # DOWNGRADE PROTECTION
    # ==========================================

    def test_downgrade_preserves_active_companion(self):

        self.set_plan("standard")

        self.assertEqual(
            self.profile.active_companion,
            "AI Assistant",
        )

        self.assertIn(
            "AI Assistant",
            get_accessible_companions(self.profile),
        )


    def test_downgrade_preserves_all_selected_companions(self):

        self.set_plan("free")

        self.assertEqual(
            set(self.profile.selected_companions),
            set(self.companions),
        )

        self.assertEqual(
            len(get_locked_companions(self.profile)),
            4,
        )


    def test_downgrade_preserves_customizations(self):

        self.profile.companion_settings[
            "Mother Figure"
        ]["name"] = "Mama"

        self.profile.save()

        self.set_plan("free")

        self.assertEqual(
            self.profile.companion_settings[
                "Mother Figure"
            ]["name"],
            "Mama",
        )


    def test_downgrade_preserves_conversations(self):

        conversation = self.create_test_conversation(
            companion="Mother Figure"
        )

        self.set_plan("free")

        self.assertTrue(
            Conversation.objects.filter(
                pk=conversation.pk
            ).exists()
        )


    def test_expired_subscription_returns_free(self):

        self.set_plan("premium", expired=True)

        self.assertEqual(
            get_effective_plan(self.profile),
            "free",
        )

        self.assertEqual(
            len(get_accessible_companions(self.profile)),
            1,
        )


    def test_upgrade_restores_locked_companions(self):

        self.set_plan("free")

        self.set_plan("premium")

        self.assertEqual(
            len(get_accessible_companions(self.profile)),
            5,
        )

        self.assertEqual(
            get_locked_companions(self.profile),
            [],
        )


    # ==========================================
    # STABLE COMPANION ACCESS
    # ==========================================

    def test_switching_does_not_change_accessible_group(self):

        self.set_plan("standard")

        original_access = get_accessible_companions(
            self.profile
        )

        response = self.post(
            switch_companion,
            {"companion": "Male Friend"},
        )

        self.assertEqual(response.status_code, 200)

        self.profile.refresh_from_db()

        self.assertEqual(
            get_accessible_companions(self.profile),
            original_access,
        )


    def test_locked_companion_switch_rejected(self):

        self.set_plan("standard")

        response = self.post(
            switch_companion,
            {"companion": "Mother Figure"},
        )

        self.assertEqual(response.status_code, 403)

        self.profile.refresh_from_db()

        self.assertEqual(
            self.profile.active_companion,
            "AI Assistant",
        )


    def test_free_user_cannot_switch_to_locked_companion(self):

        self.set_plan("free")

        response = self.post(
            switch_companion,
            {"companion": "Male Friend"},
        )

        self.assertEqual(response.status_code, 403)


    def test_unselected_companion_switch_rejected(self):

        response = self.post(
            switch_companion,
            {"companion": "Guardian"},
        )

        self.assertEqual(response.status_code, 403)


    # ==========================================
    # ADD COMPANION PROTECTION
    # ==========================================

    def test_free_user_cannot_add_companion(self):

        self.set_plan("free")

        response = self.post(
            add_companion,
            {"companion": "Guardian"},
        )

        self.assertEqual(response.status_code, 403)

        self.assertFalse(
            can_add_companion(self.profile)
        )


    def test_standard_user_cannot_exceed_limit(self):

        self.set_plan("standard")

        response = self.post(
            add_companion,
            {"companion": "Guardian"},
        )

        self.assertEqual(response.status_code, 403)


    def test_premium_user_can_add_companion(self):

        response = self.post(
            add_companion,
            {"companion": "Guardian"},
        )

        self.assertEqual(response.status_code, 200)

        self.profile.refresh_from_db()

        self.assertIn(
            "Guardian",
            self.profile.selected_companions,
        )


    def test_duplicate_companion_rejected(self):

        response = self.post(
            add_companion,
            {"companion": "Male Friend"},
        )

        self.assertEqual(response.status_code, 409)


    # ==========================================
    # LOCKED COMPANION MANAGEMENT
    # ==========================================

    def test_locked_companion_customization_rejected(self):

        self.set_plan("standard")

        response = self.post(
            update_companion_settings,
            {
                "companion": "Mother Figure",
                "name": "New Name",
            },
        )

        self.assertEqual(response.status_code, 403)


    def test_locked_companion_removal_rejected(self):

        self.set_plan("standard")

        response = self.post(
            remove_companion,
            {"companion": "Mother Figure"},
        )

        self.assertEqual(response.status_code, 403)

        self.profile.refresh_from_db()

        self.assertIn(
            "Mother Figure",
            self.profile.selected_companions,
        )

        self.assertEqual(
            self.profile.companion_replacements_used,
            0,
        )


    def test_locked_companion_replacement_rejected(self):

        self.set_plan("standard")

        response = self.post(
            replace_companion,
            {
                "oldCompanion": "Mother Figure",
                "newCompanion": "Guardian",
            },
        )

        self.assertEqual(response.status_code, 403)


    # ==========================================
    # REPLACEMENT ALLOWANCE
    # ==========================================

    def test_standard_replacement_consumes_allowance(self):

        self.set_plan("standard")

        response = self.post(
            replace_companion,
            {
                "oldCompanion": "Male Friend",
                "newCompanion": "Guardian",
            },
        )

        self.assertEqual(response.status_code, 200)

        self.profile.refresh_from_db()

        self.assertEqual(
            self.profile.companion_replacements_used,
            1,
        )


    def test_standard_replacement_limit_enforced(self):

        self.set_plan("standard")

        self.profile.companion_replacements_used = 2

        self.profile.save()

        response = self.post(
            replace_companion,
            {
                "oldCompanion": "Male Friend",
                "newCompanion": "Guardian",
            },
        )

        self.assertEqual(response.status_code, 403)

        self.assertTrue(
            self.response_data(response)[
                "replacementLimitReached"
            ]
        )


    def test_premium_replacement_not_limited(self):

        self.profile.companion_replacements_used = 100

        self.profile.save()

        response = self.post(
            replace_companion,
            {
                "oldCompanion": "Male Friend",
                "newCompanion": "Guardian",
            },
        )

        self.assertEqual(response.status_code, 200)


    # ==========================================
    # PROFILE SECURITY
    # ==========================================

    def test_downgraded_user_can_update_profile(self):

        self.set_plan("free")

        response = self.post(
            save_profile,
            {
                "firstName": "Updated",
                "selectedCompanions": (
                    self.profile.selected_companions
                ),
            },
        )

        self.assertEqual(response.status_code, 200)

        self.user.refresh_from_db()

        self.assertEqual(
            self.user.first_name,
            "Updated",
        )


    def test_profile_cannot_bypass_companion_management(self):

        self.set_plan("free")

        response = self.post(
            save_profile,
            {
                "selectedCompanions": ["Guardian"],
            },
        )

        self.assertEqual(response.status_code, 403)


    def test_profile_cannot_change_subscription_plan(self):

        self.set_plan("free")

        response = self.post(
            save_profile,
            {
                "plan": "premium",
                "subscriptionStatus": "active",
            },
        )

        self.assertEqual(response.status_code, 200)

        self.profile.refresh_from_db()

        self.assertEqual(
            get_effective_plan(self.profile),
            "free",
        )


    # ==========================================
    # CURRENT USER API
    # ==========================================

    def test_current_user_exposes_subscription_capabilities(self):

        self.set_plan("standard")

        response = self.get(current_user)

        self.assertEqual(response.status_code, 200)

        data = self.response_data(response)["user"]

        self.assertEqual(data["plan"], "standard")

        self.assertEqual(
            len(data["accessibleCompanions"]),
            3,
        )

        self.assertEqual(
            len(data["lockedCompanions"]),
            2,
        )

        self.assertIn("capabilities", data)

        self.assertIn("planCapabilities", data)


    # ==========================================
    # CONVERSATION SECURITY
    # ==========================================

    def test_conversation_uses_accessible_active_companion(self):

        self.set_plan("free")

        response = self.post(create_conversation)

        self.assertEqual(response.status_code, 201)

        data = self.response_data(response)

        self.assertEqual(
            data["conversation"]["companion"],
            "AI Assistant",
        )


    def test_locked_conversations_not_listed(self):

        self.create_test_conversation(
            companion="Mother Figure"
        )

        self.create_test_conversation(
            companion="AI Assistant"
        )

        self.set_plan("free")

        response = self.get(get_conversations)

        self.assertEqual(response.status_code, 200)

        conversations = self.response_data(
            response
        )["conversations"]

        self.assertEqual(len(conversations), 1)

        self.assertEqual(
            conversations[0]["companion"],
            "AI Assistant",
        )


    def test_locked_conversation_history_rejected(self):

        conversation = self.create_test_conversation(
            companion="Mother Figure"
        )

        self.set_plan("free")

        with self.assertRaises(Http404):

            self.get(
                get_messages,
                conversation.pk,
            )


    def test_other_users_conversation_history_rejected(self):

        other_user = User.objects.create_user(
            username="other_security_user"
        )

        conversation = self.create_test_conversation(
            companion="AI Assistant",
            user=other_user,
        )

        with self.assertRaises(Http404):

            self.get(
                get_messages,
                conversation.pk,
            )


    def test_other_users_conversation_deletion_rejected(self):

        other_user = User.objects.create_user(
            username="other_delete_user"
        )

        conversation = self.create_test_conversation(
            user=other_user
        )

        with self.assertRaises(Http404):

            self.post(
                delete_conversation,
                {},
                conversation.pk,
            )


    def test_owner_can_delete_locked_conversation(self):

        conversation = self.create_test_conversation(
            companion="Mother Figure"
        )

        self.set_plan("free")

        response = self.post(
            delete_conversation,
            {},
            conversation.pk,
        )

        self.assertEqual(response.status_code, 200)

        self.assertFalse(
            Conversation.objects.filter(
                pk=conversation.pk
            ).exists()
        )


    # ==========================================
    # MESSAGE SECURITY
    # ==========================================

    @patch("accounts.views.generate_ai_response")
    @patch("accounts.views.generate_response")
    def test_locked_conversation_message_rejected(
        self,
        fallback,
        ai,
    ):

        conversation = self.create_test_conversation(
            companion="Mother Figure"
        )

        self.set_plan("free")

        response = self.post(
            send_message,
            {"content": "Hello"},
            conversation.pk,
        )

        self.assertIn(
            response.status_code,
            (403, 404),
        )

        ai.assert_not_called()

        fallback.assert_not_called()

        self.profile.refresh_from_db()

        self.assertEqual(
            self.profile.messages_used,
            0,
        )


    @patch("accounts.views.generate_ai_response")
    @patch("accounts.views.generate_response")
    def test_daily_message_limit_enforced(
        self,
        fallback,
        ai,
    ):

        self.set_plan("free")

        self.profile.messages_used = 40

        self.profile.save()

        conversation = self.create_test_conversation()

        response = self.post(
            send_message,
            {"content": "Hello"},
            conversation.pk,
        )

        self.assertEqual(response.status_code, 429)

        ai.assert_not_called()

        fallback.assert_not_called()


    @override_settings(
        ANTHROPIC_API_KEY="test-key"
    )
    @patch("accounts.views.generate_ai_response")
    def test_successful_message_consumes_one_allowance(
        self,
        ai,
    ):

        ai.return_value = {
            "text": "Hello! How are you today?"
        }

        conversation = self.create_test_conversation()

        response = self.post(
            send_message,
            {"content": "Hello"},
            conversation.pk,
        )

        self.assertEqual(response.status_code, 201)

        self.profile.refresh_from_db()

        self.assertEqual(
            self.profile.messages_used,
            1,
        )

        self.assertEqual(
            Message.objects.filter(
                conversation=conversation
            ).count(),
            2,
        )

        ai.assert_called_once()


    @override_settings(
        ANTHROPIC_API_KEY="test-key"
    )
    @patch("accounts.views.generate_ai_response")
    def test_failed_message_refunds_allowance(
        self,
        ai,
    ):

        ai.side_effect = RuntimeError(
            "Simulated AI failure"
        )

        conversation = self.create_test_conversation()

        response = self.post(
            send_message,
            {"content": "Hello"},
            conversation.pk,
        )

        self.assertEqual(response.status_code, 500)

        self.profile.refresh_from_db()

        self.assertEqual(
            self.profile.messages_used,
            0,
        )

        self.assertEqual(
            Message.objects.filter(
                conversation=conversation
            ).count(),
            0,
        )