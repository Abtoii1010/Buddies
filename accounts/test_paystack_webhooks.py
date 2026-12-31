import json
from decimal import Decimal
from datetime import timedelta
from unittest.mock import patch

from django.test import TestCase, override_settings
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone

from .models import (
    Profile,
    SubscriptionPayment,
    PaystackWebhookEvent,
)


@override_settings(
    PAYSTACK_STANDARD_PLAN_CODE="PLAN_STANDARD_TEST",
    PAYSTACK_PREMIUM_PLAN_CODE="PLAN_PREMIUM_TEST",
)
class PaystackWebhookTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="webhookuser",
            email="webhook@example.com",
            password="TestPassword123!"
        )

        self.profile, _ = Profile.objects.get_or_create(
            user=self.user
        )

        self.payment = SubscriptionPayment.objects.create(
            user=self.user,
            plan="standard",
            amount=Decimal("14000.00"),
            currency="NGN",
            transaction_reference="BUDDIES-WEBHOOK-001",
            status="pending",
            payment_provider="paystack",
        )

        self.url = reverse("paystack_webhook")

        self.payload = {
            "event": "charge.success",
            "data": {
                "id": 123456789,
                "status": "success",
                "reference": "BUDDIES-WEBHOOK-001",
                "amount": 1400000,
                "currency": "NGN",
                "customer": {
                    "email": "webhook@example.com"
                }
            }
        }

    def post_webhook(self, payload):
        return self.client.post(
            self.url,
            data=json.dumps(payload),
            content_type="application/json"
        )

    def configure_active_subscription(self):
        now = timezone.now()

        self.profile.plan = "standard"
        self.profile.subscription_status = "active"
        self.profile.subscription_started_at = now - timedelta(days=10)
        self.profile.subscription_expires_at = now + timedelta(days=20)
        self.profile.subscription_currency = "NGN"
        self.profile.subscription_amount = Decimal("14000.00")
        self.profile.paystack_subscription_code = "SUB_test123"
        self.profile.paystack_customer_code = "CUS_test123"
        self.profile.paystack_plan_code = "PLAN_STANDARD_TEST"

        self.profile.save()

    # ==========================================
    # ORIGINAL TESTS
    # ==========================================

    @patch(
        "accounts.paystack_views.verify_paystack_webhook_signature",
        return_value=True
    )
    def test_successful_webhook_activates_subscription(
        self,
        mock_signature
    ):
        response = self.post_webhook(self.payload)

        self.assertEqual(response.status_code, 200)

        self.profile.refresh_from_db()
        self.payment.refresh_from_db()

        self.assertEqual(self.profile.plan, "standard")
        self.assertEqual(
            self.profile.subscription_status,
            "active"
        )
        self.assertEqual(
            self.payment.status,
            "successful"
        )

    @patch(
        "accounts.paystack_views.verify_paystack_webhook_signature",
        return_value=True
    )
    def test_duplicate_webhook_does_not_extend_subscription(
        self,
        mock_signature
    ):
        self.post_webhook(self.payload)

        self.profile.refresh_from_db()
        original_expiry = self.profile.subscription_expires_at

        response = self.post_webhook(self.payload)

        self.profile.refresh_from_db()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            self.profile.subscription_expires_at,
            original_expiry
        )
        self.assertEqual(
            PaystackWebhookEvent.objects.count(),
            1
        )

    @patch(
        "accounts.paystack_views.verify_paystack_webhook_signature",
        return_value=False
    )
    def test_invalid_webhook_signature_is_rejected(
        self,
        mock_signature
    ):
        response = self.post_webhook(self.payload)

        self.assertEqual(response.status_code, 401)
        self.assertEqual(
            PaystackWebhookEvent.objects.count(),
            0
        )

    @patch(
        "accounts.paystack_views.verify_paystack_webhook_signature",
        return_value=True
    )
    def test_failed_charge_does_not_activate_subscription(
        self,
        mock_signature
    ):
        payload = json.loads(json.dumps(self.payload))
        payload["data"]["status"] = "failed"

        response = self.post_webhook(payload)

        self.assertEqual(response.status_code, 500)

        self.profile.refresh_from_db()
        self.payment.refresh_from_db()

        self.assertEqual(self.profile.plan, "free")
        self.assertEqual(self.payment.status, "pending")

    # ==========================================
    # SUBSCRIPTION RENEWAL TESTS
    # ==========================================

    def make_renewal_payload(self, reference):
        return {
            "event": "charge.success",
            "data": {
                "id": 987654321,
                "status": "success",
                "reference": reference,
                "amount": 1400000,
                "currency": "NGN",
                "customer": {
                    "email": "webhook@example.com",
                    "customer_code": "CUS_test123"
                },
                "subscription": {
                    "subscription_code": "SUB_test123"
                }
            }
        }

    @patch(
        "accounts.paystack_views.verify_paystack_webhook_signature",
        return_value=True
    )
    def test_successful_renewal_extends_subscription(
        self,
        mock_signature
    ):
        self.configure_active_subscription()

        original_expiry = self.profile.subscription_expires_at

        payload = self.make_renewal_payload(
            "BUDDIES-RENEWAL-001"
        )

        response = self.post_webhook(payload)

        self.assertEqual(response.status_code, 200)

        self.profile.refresh_from_db()

        self.assertGreater(
            self.profile.subscription_expires_at,
            original_expiry
        )

        self.assertEqual(self.profile.plan, "standard")
        self.assertEqual(
            self.profile.subscription_status,
            "active"
        )

        renewal = SubscriptionPayment.objects.get(
            transaction_reference="BUDDIES-RENEWAL-001"
        )

        self.assertEqual(renewal.status, "successful")
        self.assertEqual(renewal.plan, "standard")
        self.assertEqual(renewal.currency, "NGN")

    @patch(
        "accounts.paystack_views.verify_paystack_webhook_signature",
        return_value=True
    )
    def test_duplicate_renewal_does_not_extend_twice(
        self,
        mock_signature
    ):
        self.configure_active_subscription()

        payload = self.make_renewal_payload(
            "BUDDIES-RENEWAL-002"
        )

        first_response = self.post_webhook(payload)

        self.assertEqual(first_response.status_code, 200)

        self.profile.refresh_from_db()
        first_expiry = self.profile.subscription_expires_at

        second_response = self.post_webhook(payload)

        self.profile.refresh_from_db()

        self.assertEqual(second_response.status_code, 200)
        self.assertEqual(
            self.profile.subscription_expires_at,
            first_expiry
        )

        self.assertEqual(
            SubscriptionPayment.objects.filter(
                transaction_reference="BUDDIES-RENEWAL-002"
            ).count(),
            1
        )

    @patch(
        "accounts.paystack_views.verify_paystack_webhook_signature",
        return_value=True
    )
    def test_renewal_with_wrong_amount_is_rejected(
        self,
        mock_signature
    ):
        self.configure_active_subscription()

        original_expiry = self.profile.subscription_expires_at

        payload = self.make_renewal_payload(
            "BUDDIES-RENEWAL-003"
        )

        payload["data"]["amount"] = 500000

        response = self.post_webhook(payload)

        self.assertEqual(response.status_code, 500)

        self.profile.refresh_from_db()

        self.assertEqual(
            self.profile.subscription_expires_at,
            original_expiry
        )

        self.assertFalse(
            SubscriptionPayment.objects.filter(
                transaction_reference="BUDDIES-RENEWAL-003"
            ).exists()
        )

    # ==========================================
    # FAILED RENEWAL TESTS
    # ==========================================

    @patch(
        "accounts.paystack_views.verify_paystack_webhook_signature",
        return_value=True
    )
    def test_failed_invoice_preserves_existing_access(
        self,
        mock_signature
    ):
        self.configure_active_subscription()

        original_expiry = self.profile.subscription_expires_at

        payload = {
            "event": "invoice.payment_failed",
            "data": {
                "subscription": {
                    "subscription_code": "SUB_test123"
                },
                "customer": {
                    "email": "webhook@example.com",
                    "customer_code": "CUS_test123"
                }
            }
        }

        response = self.post_webhook(payload)

        self.assertEqual(response.status_code, 200)

        self.profile.refresh_from_db()

        self.assertEqual(self.profile.plan, "standard")
        self.assertEqual(
            self.profile.subscription_status,
            "active"
        )
        self.assertEqual(
            self.profile.subscription_expires_at,
            original_expiry
        )

    # ==========================================
    # CANCELLATION TESTS
    # ==========================================

    @patch(
        "accounts.paystack_views.verify_paystack_webhook_signature",
        return_value=True
    )
    def test_subscription_not_renew_preserves_paid_access(
        self,
        mock_signature
    ):
        self.configure_active_subscription()

        original_expiry = self.profile.subscription_expires_at

        payload = {
            "event": "subscription.not_renew",
            "data": {
                "subscription_code": "SUB_test123",
                "customer": {
                    "email": "webhook@example.com",
                    "customer_code": "CUS_test123"
                }
            }
        }

        response = self.post_webhook(payload)

        self.assertEqual(response.status_code, 200)

        self.profile.refresh_from_db()

        self.assertEqual(self.profile.plan, "standard")
        self.assertEqual(
            self.profile.subscription_status,
            "cancelled"
        )
        self.assertTrue(self.profile.cancel_at_period_end)

        self.assertEqual(
            self.profile.subscription_expires_at,
            original_expiry
        )

    # ==========================================
    # SUBSCRIPTION IDENTIFIER TESTS
    # ==========================================

    @override_settings(
        PAYSTACK_STANDARD_PLAN_CODE="PLAN_STANDARD_TEST"
    )
    @patch(
        "accounts.paystack_views.verify_paystack_webhook_signature",
        return_value=True
    )
    def test_subscription_created_saves_paystack_identifiers(
        self,
        mock_signature
    ):
        payload = {
            "event": "subscription.create",
            "data": {
                "subscription_code": "SUB_created123",
                "email_token": "TOKEN_created123",
                "customer": {
                    "email": "webhook@example.com",
                    "customer_code": "CUS_created123"
                },
                "plan": {
                    "plan_code": "PLAN_STANDARD_TEST"
                }
            }
        }

        response = self.post_webhook(payload)

        self.assertEqual(response.status_code, 200)

        self.profile.refresh_from_db()

        self.assertEqual(
            self.profile.paystack_subscription_code,
            "SUB_created123"
        )
        self.assertEqual(
            self.profile.paystack_customer_code,
            "CUS_created123"
        )
        self.assertEqual(
            self.profile.paystack_email_token,
            "TOKEN_created123"
        )
    @patch(
        "accounts.paystack_views.verify_paystack_webhook_signature",
        return_value=True
    )
    def test_email_alone_cannot_identify_renewal(
        self,
        mock_signature
    ):
        self.configure_active_subscription()

        payload = self.make_renewal_payload(
            "BUDDIES-EMAIL-ONLY-001"
        )

        payload["data"]["subscription"] = {}

        response = self.post_webhook(payload)

        self.assertEqual(response.status_code, 500)

        self.assertFalse(
            SubscriptionPayment.objects.filter(
                transaction_reference="BUDDIES-EMAIL-ONLY-001"
            ).exists()
        )

    @patch(
        "accounts.paystack_views.verify_paystack_webhook_signature",
        return_value=True
    )
    def test_subscription_disable_preserves_paid_access(
        self,
        mock_signature
    ):
        self.configure_active_subscription()

        original_expiry = self.profile.subscription_expires_at

        payload = {
            "event": "subscription.disable",
            "data": {
                "subscription_code": "SUB_test123",
                "customer": {
                    "email": "webhook@example.com",
                    "customer_code": "CUS_test123"
                }
            }
        }

        response = self.post_webhook(payload)

        self.assertEqual(response.status_code, 200)

        self.profile.refresh_from_db()

        self.assertEqual(self.profile.plan, "standard")
        self.assertEqual(
            self.profile.subscription_status,
            "cancelled"
        )
        self.assertTrue(self.profile.cancel_at_period_end)

        self.assertEqual(
            self.profile.subscription_expires_at,
            original_expiry
        )
class SubscriptionCancellationTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="canceluser",
            email="cancel@example.com",
            password="TestPassword123!"
        )

        self.profile, _ = Profile.objects.get_or_create(
            user=self.user
        )

        now = timezone.now()

        self.profile.plan = "standard"
        self.profile.subscription_status = "active"
        self.profile.subscription_started_at = now - timedelta(days=10)
        self.profile.subscription_expires_at = now + timedelta(days=20)
        self.profile.paystack_subscription_code = "SUB_test123"
        self.profile.paystack_email_token = "TOKEN_test123"
        self.profile.save()

        self.client.login(
            username="canceluser",
            password="TestPassword123!"
        )

        self.url = reverse("cancel_subscription")

    @override_settings(
        PAYSTACK_SECRET_KEY="sk_test_example",
        PAYSTACK_BASE_URL="https://api.paystack.co"
    )
    @patch("accounts.paystack_views.requests.post")
    def test_successful_subscription_cancellation(self, mock_post):
        mock_response = mock_post.return_value
        mock_response.ok = True
        mock_response.json.return_value = {"status": True}

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 200)

        self.profile.refresh_from_db()

        self.assertTrue(self.profile.cancel_at_period_end)
        self.assertEqual(
            self.profile.subscription_status,
            "cancelled"
        )
        self.assertEqual(self.profile.plan, "standard")
        mock_post.assert_called_once()

    @override_settings(
        PAYSTACK_SECRET_KEY="sk_test_example",
        PAYSTACK_BASE_URL="https://api.paystack.co"
    )
    @patch("accounts.paystack_views.requests.post")
    def test_paystack_rejection_does_not_cancel_subscription(
        self,
        mock_post
    ):
        mock_response = mock_post.return_value
        mock_response.ok = False
        mock_response.json.return_value = {
            "status": False,
            "message": "Cancellation failed"
        }

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 502)

        self.profile.refresh_from_db()

        self.assertFalse(self.profile.cancel_at_period_end)
        self.assertEqual(self.profile.subscription_status, "active")

    def test_free_account_cannot_cancel_subscription(self):
        self.profile.plan = "free"
        self.profile.subscription_status = "free"
        self.profile.save()

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 400)
