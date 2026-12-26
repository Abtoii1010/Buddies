from datetime import timedelta

from django.test import TestCase
from django.contrib.auth.models import User
from django.utils import timezone
from unittest.mock import Mock, patch
from decimal import Decimal
from django.urls import reverse

from .models import SubscriptionPayment


from .models import Profile
from .views import (
    PLAN_LIMITS,
    refresh_subscription,
    reset_daily_usage,
    reset_monthly_voice_usage,
)


class SubscriptionPlanTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="testuser",
            email="test@example.com",
            password="TestPassword123!"
        )

        self.profile, created = Profile.objects.get_or_create(
            user=self.user
        )

    def test_free_plan_limits(self):
        limits = PLAN_LIMITS["free"]

        self.assertEqual(limits["messages"], 40)
        self.assertEqual(limits["companions"], 1)
        self.assertEqual(limits["voice_minutes"], 0)

    def test_standard_plan_limits(self):
        limits = PLAN_LIMITS["standard"]

        self.assertEqual(limits["messages"], 100)
        self.assertEqual(limits["companions"], 3)
        self.assertEqual(limits["voice_minutes"], 20)

    def test_premium_plan_limits(self):
        limits = PLAN_LIMITS["premium"]

        self.assertEqual(limits["messages"], 250)
        self.assertEqual(limits["companions"], 10)
        self.assertEqual(limits["voice_minutes"], 60)


class SubscriptionStatusTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="subscriber",
            email="subscriber@example.com",
            password="TestPassword123!"
        )

        self.profile, created = Profile.objects.get_or_create(
            user=self.user
        )

    def test_expired_subscription_downgrades_to_free(self):

        self.profile.plan = "standard"
        self.profile.subscription_status = "active"
        self.profile.subscription_expires_at = (
            timezone.now() - timedelta(days=1)
        )

        self.profile.save()

        refresh_subscription(self.profile)

        self.profile.refresh_from_db()

        self.assertEqual(self.profile.plan, "free")
        self.assertEqual(
            self.profile.subscription_status,
            "expired"
        )

    def test_active_subscription_remains_active(self):

        self.profile.plan = "standard"
        self.profile.subscription_status = "active"
        self.profile.subscription_expires_at = (
            timezone.now() + timedelta(days=15)
        )

        self.profile.save()

        refresh_subscription(self.profile)

        self.profile.refresh_from_db()

        self.assertEqual(self.profile.plan, "standard")
        self.assertEqual(
            self.profile.subscription_status,
            "active"
        )

    def test_cancelled_subscription_keeps_access_until_expiry(self):

        self.profile.plan = "premium"
        self.profile.subscription_status = "cancelled"
        self.profile.subscription_expires_at = (
            timezone.now() + timedelta(days=5)
        )

        self.profile.save()

        refresh_subscription(self.profile)

        self.profile.refresh_from_db()

        self.assertEqual(self.profile.plan, "premium")
        self.assertEqual(
            self.profile.subscription_status,
            "cancelled"
        )


class UsageResetTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="usageuser",
            email="usage@example.com",
            password="TestPassword123!"
        )

        self.profile, created = Profile.objects.get_or_create(
            user=self.user
        )

    def test_daily_message_usage_resets(self):

        self.profile.messages_used = 35
        self.profile.usage_date = (
            timezone.localdate() - timedelta(days=1)
        )

        self.profile.save()

        reset_daily_usage(self.profile)

        self.profile.refresh_from_db()

        self.assertEqual(self.profile.messages_used, 0)
        self.assertEqual(
            self.profile.usage_date,
            timezone.localdate()
        )

    def test_monthly_voice_usage_resets(self):

        today = timezone.localdate()

        previous_month = (
            today.replace(day=1) - timedelta(days=1)
        ).replace(day=1)

        self.profile.voice_minutes_used = 15
        self.profile.voice_usage_month = previous_month

        self.profile.save()

        reset_monthly_voice_usage(self.profile)

        self.profile.refresh_from_db()

        self.assertEqual(self.profile.voice_minutes_used, 0)
        self.assertEqual(
            self.profile.voice_usage_month,
            today.replace(day=1)
        )

class PaystackVerificationTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="paymentuser",
            email="payment@example.com",
            password="TestPassword123!"
        )

        self.profile, _ = Profile.objects.get_or_create(
            user=self.user
        )

        self.payment = SubscriptionPayment.objects.create(
            user=self.user,
            plan="standard",
            amount=Decimal("14.99"),
            currency="USD",
            transaction_reference="BUDDIES-TEST-001",
            status="pending"
        )

        self.client.force_login(self.user)

        self.url = reverse("verify_payment")

    def mock_paystack_response(
        self,
        status="success",
        amount=1499,
        currency="USD"
    ):

        mock_response = Mock()

        mock_response.status_code = 200

        mock_response.json.return_value = {
            "status": True,
            "data": {
                "status": status,
                "reference": "BUDDIES-TEST-001",
                "amount": amount,
                "currency": currency,
                "customer": {
                    "email": "payment@example.com"
                }
            }
        }

        return mock_response

    @patch("accounts.paystack_views.requests.get")
    def test_successful_payment_activates_plan(self, mock_get):

        mock_get.return_value = self.mock_paystack_response()

        response = self.client.post(
            self.url,
            data={
                "reference": "BUDDIES-TEST-001"
            },
            content_type="application/json"
        )

        self.assertEqual(response.status_code, 200)

        self.profile.refresh_from_db()
        self.payment.refresh_from_db()

        self.assertEqual(self.profile.plan, "standard")
        self.assertEqual(
            self.profile.subscription_status,
            "active"
        )
        self.assertEqual(self.payment.status, "successful")

    @patch("accounts.paystack_views.requests.get")
    def test_failed_payment_does_not_activate_plan(self, mock_get):

        mock_get.return_value = self.mock_paystack_response(
            status="failed"
        )

        response = self.client.post(
            self.url,
            data={
                "reference": "BUDDIES-TEST-001"
            },
            content_type="application/json"
        )

        self.assertEqual(response.status_code, 400)

        self.profile.refresh_from_db()
        self.payment.refresh_from_db()

        self.assertEqual(self.profile.plan, "free")
        self.assertEqual(self.payment.status, "failed")

    @patch("accounts.paystack_views.requests.get")
    def test_incorrect_amount_is_rejected(self, mock_get):

        mock_get.return_value = self.mock_paystack_response(
            amount=500
        )

        response = self.client.post(
            self.url,
            data={
                "reference": "BUDDIES-TEST-001"
            },
            content_type="application/json"
        )

        self.assertEqual(response.status_code, 400)

        self.profile.refresh_from_db()

        self.assertEqual(self.profile.plan, "free")

    @patch("accounts.paystack_views.requests.get")
    def test_user_cannot_verify_another_users_payment(self, mock_get):

        other_user = User.objects.create_user(
            username="anotheruser",
            email="another@example.com",
            password="TestPassword123!"
        )

        self.client.force_login(other_user)

        response = self.client.post(
            self.url,
            data={
                "reference": "BUDDIES-TEST-001"
            },
            content_type="application/json"
        )

        self.assertEqual(response.status_code, 404)

        mock_get.assert_not_called()

    @patch("accounts.paystack_views.requests.get")
    def test_repeated_verification_does_not_extend_subscription(
        self,
        mock_get
    ):

        mock_get.return_value = self.mock_paystack_response()

        self.client.post(
            self.url,
            data={
                "reference": "BUDDIES-TEST-001"
            },
            content_type="application/json"
        )

        self.profile.refresh_from_db()

        original_expiry = self.profile.subscription_expires_at

        response = self.client.post(
            self.url,
            data={
                "reference": "BUDDIES-TEST-001"
            },
            content_type="application/json"
        )

        self.profile.refresh_from_db()

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            self.profile.subscription_expires_at,
            original_expiry
        )

        self.assertEqual(mock_get.call_count, 1)

# ==========================================
# ACCOUNT SECURITY TESTS
# ==========================================

class AccountSecurityTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="securityuser",
            email="security@example.com",
            password="TestPassword123!"
        )

        self.client.force_login(self.user)

    def test_password_changes_successfully(self):
        response = self.client.post(
            reverse("change_password"),
            data={
                "currentPassword": "TestPassword123!",
                "newPassword": "AnotherSecurePassword456!",
                "confirmPassword": "AnotherSecurePassword456!"
            },
            content_type="application/json"
        )

        self.assertEqual(response.status_code, 200)

        self.user.refresh_from_db()

        self.assertTrue(
            self.user.check_password("AnotherSecurePassword456!")
        )

    def test_incorrect_current_password_is_rejected(self):
        response = self.client.post(
            reverse("change_password"),
            data={
                "currentPassword": "WrongPassword123!",
                "newPassword": "AnotherSecurePassword456!",
                "confirmPassword": "AnotherSecurePassword456!"
            },
            content_type="application/json"
        )

        self.assertEqual(response.status_code, 400)

        self.user.refresh_from_db()

        self.assertTrue(
            self.user.check_password("TestPassword123!")
        )

    def test_password_mismatch_is_rejected(self):
        response = self.client.post(
            reverse("change_password"),
            data={
                "currentPassword": "TestPassword123!",
                "newPassword": "AnotherSecurePassword456!",
                "confirmPassword": "DifferentPassword789!"
            },
            content_type="application/json"
        )

        self.assertEqual(response.status_code, 400)

    def test_logout_works(self):
        response = self.client.post(reverse("user_logout"))

        self.assertEqual(response.status_code, 200)

        self.assertNotIn(
            "_auth_user_id",
            self.client.session
        )
