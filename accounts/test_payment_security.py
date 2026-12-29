import hashlib
import hmac
import json

from datetime import timedelta
from decimal import Decimal
from uuid import uuid4

from django.contrib.auth.models import User
from django.test import TestCase, RequestFactory, override_settings
from django.utils import timezone

from .models import (
    Profile,
    SubscriptionPayment,
)

from .subscription_engine import (
    get_effective_plan,
    get_subscription_capabilities,
)

from .payment_subscription_engine import (
    validate_payment_amount,
    resolve_payment_plan,
)

from .paystack_views import (
    handle_successful_charge,
    handle_failed_invoice,
    handle_subscription_cancellation,
    handle_subscription_disabled,
    verify_paystack_webhook_signature,
)


@override_settings(
    PAYSTACK_STANDARD_PLAN_CODE="PLN_test_standard",
    PAYSTACK_PREMIUM_PLAN_CODE="PLN_test_premium",
    PAYSTACK_SECRET_KEY="sk_test_buddies_security",
    PAYSTACK_WEBHOOK_SECRET="",
)
class PaymentSecurityTests(TestCase):

    def setUp(self):

        self.user = User.objects.create_user(
            username="payment_security_user",
            email="payment-security@example.com",
            password="TestPassword123!",
        )

        self.profile, _ = Profile.objects.get_or_create(
            user=self.user
        )

        self.profile.plan = "free"
        self.profile.subscription_status = "free"

        self.profile.selected_companions = [
            "Male Friend",
            "Female Friend",
            "AI Assistant",
        ]

        self.profile.active_companion = "AI Assistant"

        self.profile.save()

        self.factory = RequestFactory()


    # ==========================================
    # TEST HELPERS
    # ==========================================

    def create_payment(self, plan="premium"):

        amount = (
            Decimal("28000")
            if plan == "premium"
            else Decimal("14000")
        )

        return SubscriptionPayment.objects.create(
            user=self.user,
            plan=plan,
            amount=amount,
            currency="NGN",
            payment_provider="paystack",
            transaction_reference=(
                "TEST_" + uuid4().hex
            ),
            status="pending",
        )


    def build_charge(self, payment):

        return {
            "reference": payment.transaction_reference,

            "status": "success",

            "amount": int(payment.amount * 100),

            "currency": payment.currency,

            "id": 123456,

            "customer": {
                "email": self.user.email,
                "customer_code": "CUS_test_security",
            },

            "subscription": {
                "subscription_code": "SUB_test_security",
                "email_token": "TOKEN_test_security",
            },
        }


    def activate_subscription(self, plan="premium"):

        payment = self.create_payment(plan)

        event = self.build_charge(payment)

        handle_successful_charge(event)

        self.profile.refresh_from_db()

        payment.refresh_from_db()

        return payment


    def build_subscription_event(self):

        return {
            "subscription_code": (
                self.profile.paystack_subscription_code
            ),

            "customer": {
                "email": self.user.email,
                "customer_code": (
                    self.profile.paystack_customer_code
                ),
            },
        }


    # ==========================================
    # FREE PLAN PROTECTION
    # ==========================================

    def test_free_user_has_free_access(self):

        self.assertEqual(
            get_effective_plan(self.profile),
            "free",
        )


    def test_pending_payment_does_not_unlock_access(self):

        self.create_payment("premium")

        self.profile.refresh_from_db()

        self.assertEqual(
            get_effective_plan(self.profile),
            "free",
        )


    # ==========================================
    # SUCCESSFUL PAYMENTS
    # ==========================================

    def test_standard_payment_unlocks_standard(self):

        payment = self.activate_subscription("standard")

        self.assertEqual(
            payment.status,
            "successful",
        )

        self.assertEqual(
            get_effective_plan(self.profile),
            "standard",
        )

        capabilities = get_subscription_capabilities(
            self.profile
        )

        self.assertEqual(
            capabilities["companionLimit"],
            3,
        )

        self.assertEqual(
            capabilities["intelligence"]["intelligenceName"],
            "Advanced",
        )


    def test_premium_payment_unlocks_premium(self):

        payment = self.activate_subscription("premium")

        self.assertEqual(
            payment.status,
            "successful",
        )

        self.assertEqual(
            get_effective_plan(self.profile),
            "premium",
        )

        capabilities = get_subscription_capabilities(
            self.profile
        )

        self.assertEqual(
            capabilities["companionLimit"],
            10,
        )

        self.assertEqual(
            capabilities["intelligence"]["intelligenceName"],
            "Expert",
        )


    # ==========================================
    # INVALID PAYMENT PROTECTION
    # ==========================================

    def test_incorrect_amount_rejected(self):

        payment = self.create_payment()

        event = self.build_charge(payment)

        event["amount"] = 100

        with self.assertRaises(ValueError):

            handle_successful_charge(event)

        self.profile.refresh_from_db()

        self.assertEqual(
            get_effective_plan(self.profile),
            "free",
        )


    def test_incorrect_currency_rejected(self):

        payment = self.create_payment()

        event = self.build_charge(payment)

        event["currency"] = "USD"

        with self.assertRaises(ValueError):

            handle_successful_charge(event)

        self.profile.refresh_from_db()

        self.assertEqual(
            get_effective_plan(self.profile),
            "free",
        )


    def test_incorrect_customer_rejected(self):

        payment = self.create_payment()

        event = self.build_charge(payment)

        event["customer"]["email"] = (
            "another-user@example.com"
        )

        with self.assertRaises(ValueError):

            handle_successful_charge(event)

        self.profile.refresh_from_db()

        self.assertEqual(
            get_effective_plan(self.profile),
            "free",
        )


    def test_failed_charge_rejected(self):

        payment = self.create_payment()

        event = self.build_charge(payment)

        event["status"] = "failed"

        with self.assertRaises(ValueError):

            handle_successful_charge(event)

        self.profile.refresh_from_db()

        self.assertEqual(
            get_effective_plan(self.profile),
            "free",
        )


    def test_unknown_reference_rejected(self):

        payment = self.create_payment()

        event = self.build_charge(payment)

        event["reference"] = "UNKNOWN_REFERENCE"

        with self.assertRaises(ValueError):

            handle_successful_charge(event)

        self.profile.refresh_from_db()

        self.assertEqual(
            get_effective_plan(self.profile),
            "free",
        )


    # ==========================================
    # DUPLICATE PAYMENT PROTECTION
    # ==========================================

    def test_duplicate_payment_does_not_extend_expiry(self):

        payment = self.activate_subscription()

        original_expiry = (
            self.profile.subscription_expires_at
        )

        event = self.build_charge(payment)

        handle_successful_charge(event)

        self.profile.refresh_from_db()

        self.assertEqual(
            self.profile.subscription_expires_at,
            original_expiry,
        )

        self.assertEqual(
            SubscriptionPayment.objects.filter(
                transaction_reference=(
                    payment.transaction_reference
                )
            ).count(),
            1,
        )


    # ==========================================
    # SUBSCRIPTION EXPIRATION
    # ==========================================

    def test_expired_premium_returns_free(self):

        self.activate_subscription()

        self.profile.subscription_expires_at = (
            timezone.now() - timedelta(days=1)
        )

        self.profile.save()

        self.assertEqual(
            get_effective_plan(self.profile),
            "free",
        )


    # ==========================================
    # RENEWAL PROTECTION
    # ==========================================

    def test_expired_subscription_renewal_restores_plan(self):

        payment = self.activate_subscription()

        self.profile.plan = "free"

        self.profile.subscription_status = "expired"

        self.profile.subscription_expires_at = (
            timezone.now() - timedelta(days=1)
        )

        self.profile.save()

        event = self.build_charge(payment)

        event["reference"] = (
            "RENEWAL_" + uuid4().hex
        )

        event["id"] = 654321

        handle_successful_charge(event)

        self.profile.refresh_from_db()

        self.assertEqual(
            get_effective_plan(self.profile),
            "premium",
        )

        self.assertGreater(
            self.profile.subscription_expires_at,
            timezone.now(),
        )


    def test_duplicate_renewal_does_not_extend_expiry(self):

        payment = self.activate_subscription()

        event = self.build_charge(payment)

        event["reference"] = (
            "RENEWAL_" + uuid4().hex
        )

        event["id"] = 654322

        handle_successful_charge(event)

        self.profile.refresh_from_db()

        original_expiry = (
            self.profile.subscription_expires_at
        )

        handle_successful_charge(event)

        self.profile.refresh_from_db()

        self.assertEqual(
            self.profile.subscription_expires_at,
            original_expiry,
        )

        self.assertEqual(
            SubscriptionPayment.objects.filter(
                transaction_reference=event["reference"]
            ).count(),
            1,
        )


    def test_incorrect_renewal_amount_rejected(self):

        payment = self.activate_subscription()

        original_expiry = (
            self.profile.subscription_expires_at
        )

        event = self.build_charge(payment)

        event["reference"] = (
            "RENEWAL_" + uuid4().hex
        )

        event["amount"] = 100

        with self.assertRaises(ValueError):

            handle_successful_charge(event)

        self.profile.refresh_from_db()

        self.assertEqual(
            self.profile.subscription_expires_at,
            original_expiry,
        )


    # ==========================================
    # CANCELLATION PROTECTION
    # ==========================================

    def test_cancelled_subscription_preserves_paid_access(self):

        self.activate_subscription()

        event = self.build_subscription_event()

        handle_subscription_cancellation(event)

        self.profile.refresh_from_db()

        self.assertTrue(
            self.profile.cancel_at_period_end
        )

        self.assertEqual(
            self.profile.subscription_status,
            "cancelled",
        )

        self.assertEqual(
            get_effective_plan(self.profile),
            "premium",
        )


    def test_cancelled_subscription_expires_normally(self):

        self.activate_subscription()

        event = self.build_subscription_event()

        handle_subscription_cancellation(event)

        self.profile.refresh_from_db()

        self.profile.subscription_expires_at = (
            timezone.now() - timedelta(days=1)
        )

        self.profile.save()

        self.assertEqual(
            get_effective_plan(self.profile),
            "free",
        )


    def test_disabled_subscription_preserves_paid_period(self):

        self.activate_subscription()

        event = self.build_subscription_event()

        handle_subscription_disabled(event)

        self.profile.refresh_from_db()

        self.assertEqual(
            get_effective_plan(self.profile),
            "premium",
        )

        self.assertTrue(
            self.profile.cancel_at_period_end
        )


    def test_failed_invoice_does_not_remove_paid_access(self):

        self.activate_subscription()

        original_expiry = (
            self.profile.subscription_expires_at
        )

        event = self.build_subscription_event()

        handle_failed_invoice(event)

        self.profile.refresh_from_db()

        self.assertEqual(
            self.profile.subscription_expires_at,
            original_expiry,
        )

        self.assertEqual(
            get_effective_plan(self.profile),
            "premium",
        )


    # ==========================================
    # PAYMENT AMOUNT VALIDATION
    # ==========================================

    def test_strict_payment_amount_validation(self):

        self.assertTrue(
            validate_payment_amount(
                "28000",
                2800000,
            )
        )

        invalid_amounts = [
            100,
            -100,
            0,
            True,
            "2800000",
            2800000.0,
            None,
        ]

        for amount in invalid_amounts:

            with self.subTest(amount=amount):

                self.assertFalse(
                    validate_payment_amount(
                        "28000",
                        amount,
                    )
                )


    # ==========================================
    # PAYMENT PLAN VALIDATION
    # ==========================================

    def test_unknown_plan_code_rejected(self):

        self.assertIsNone(
            resolve_payment_plan("INVALID_PLAN")
        )


    @override_settings(
        PAYSTACK_STANDARD_PLAN_CODE="PLN_duplicate",
        PAYSTACK_PREMIUM_PLAN_CODE="PLN_duplicate",
    )
    def test_ambiguous_plan_code_rejected(self):

        self.assertIsNone(
            resolve_payment_plan("PLN_duplicate")
        )


    # ==========================================
    # WEBHOOK SIGNATURE SECURITY
    # ==========================================

    def test_missing_webhook_signature_rejected(self):

        request = self.factory.post(
            "/webhook/",
            data=json.dumps({
                "event": "charge.success",
            }),
            content_type="application/json",
        )

        self.assertFalse(
            verify_paystack_webhook_signature(request)
        )


    def test_invalid_webhook_signature_rejected(self):

        request = self.factory.post(
            "/webhook/",
            data=json.dumps({
                "event": "charge.success",
            }),
            content_type="application/json",
            HTTP_X_PAYSTACK_SIGNATURE="invalid",
        )

        self.assertFalse(
            verify_paystack_webhook_signature(request)
        )


    def test_valid_webhook_signature_accepted(self):

        payload = json.dumps({
            "event": "charge.success",
        })

        signature = hmac.new(
            b"sk_test_buddies_security",
            payload.encode("utf-8"),
            hashlib.sha512,
        ).hexdigest()

        request = self.factory.post(
            "/webhook/",
            data=payload,
            content_type="application/json",
            HTTP_X_PAYSTACK_SIGNATURE=signature,
        )

        self.assertTrue(
            verify_paystack_webhook_signature(request)
        )


    def test_modified_webhook_payload_rejected(self):

        original_payload = json.dumps({
            "event": "charge.success",
            "amount": 2800000,
        })

        signature = hmac.new(
            b"sk_test_buddies_security",
            original_payload.encode("utf-8"),
            hashlib.sha512,
        ).hexdigest()

        modified_payload = json.dumps({
            "event": "charge.success",
            "amount": 100,
        })

        request = self.factory.post(
            "/webhook/",
            data=modified_payload,
            content_type="application/json",
            HTTP_X_PAYSTACK_SIGNATURE=signature,
        )

        self.assertFalse(
            verify_paystack_webhook_signature(request)
        )