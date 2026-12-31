import json

from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase, RequestFactory, override_settings
from django.utils import timezone
from django.core.files.uploadedfile import SimpleUploadedFile

from .models import (
    Profile,
    Conversation,
    Message,
    CompanionMemory,
)

from .views import (
    initialize_companions,
    send_message,
)

from .ai_engine import (
    get_ai_history,
    prepare_api_messages,
    build_memory_context,
)


@override_settings(ANTHROPIC_API_KEY="test-key")
class MemoryEndpointTests(TestCase):

    def setUp(self):

        self.factory = RequestFactory()

        self.user = User.objects.create_user(
            username="memory_endpoint_user",
            email="memory-endpoint@example.com",
            password="TestPassword123!",
        )

        self.profile, _ = Profile.objects.get_or_create(
            user=self.user
        )

        self.profile.selected_companions = [
            "AI Assistant",
        ]

        self.profile.active_companion = "AI Assistant"
        self.profile.companion_settings = {}
        self.profile.usage_date = timezone.localdate()
        self.profile.messages_used = 0

        self.set_plan("premium")

        self.conversation = Conversation.objects.create(
            user=self.user,
            companion="AI Assistant",
        )

    def set_plan(self, plan):

        self.profile.plan = plan

        self.profile.subscription_status = (
            "free" if plan == "free" else "active"
        )

        self.profile.subscription_expires_at = (
            None
            if plan == "free"
            else timezone.now() + timedelta(days=30)
        )

        self.profile.save()

        initialize_companions(self.profile)

        self.profile.refresh_from_db()

    def send(self, content, conversation=None):

        conversation = conversation or self.conversation

        request = self.factory.post(
            "/test/",
            data=json.dumps({"content": content}),
            content_type="application/json",
        )

        request.user = self.user
        request._dont_enforce_csrf_checks = True

        return send_message(
            request,
            conversation.pk,
        )

    def create_memory(
        self,
        content="I like football",
        memory_type="interest",
    ):

        return CompanionMemory.objects.create(
            user=self.user,
            memory_type=memory_type,
            content=content,
        )

    def create_history(
        self,
        content="I like football",
        conversation=None,
        role="user",
    ):

        return Message.objects.create(
            conversation=conversation or self.conversation,
            role=role,
            content=content,
        )

    @patch("accounts.views.generate_ai_response")
    def test_normal_message_extracts_memory(self, ai):

        ai.return_value = {
            "text": "That sounds interesting!"
        }

        response = self.send("I like football")

        self.assertEqual(response.status_code, 201)

        self.assertTrue(
            CompanionMemory.objects.filter(
                user=self.user,
                content__iexact="I like football",
            ).exists()
        )

        ai.assert_called_once()

    @patch("accounts.views.generate_ai_response")
    def test_normal_message_saved_once(self, ai):

        ai.return_value = {
            "text": "Nice!"
        }

        response = self.send("I like football")

        self.assertEqual(response.status_code, 201)

        self.assertEqual(
            CompanionMemory.objects.filter(
                user=self.user,
                content__iexact="I like football",
            ).count(),
            1,
        )

    @patch("accounts.views.generate_ai_response")
    def test_forget_command_bypasses_provider(self, ai):

        memory = self.create_memory()

        response = self.send(
            "Forget that I like football"
        )

        self.assertEqual(response.status_code, 201)

        self.assertFalse(
            CompanionMemory.objects.filter(
                pk=memory.pk
            ).exists()
        )

        ai.assert_not_called()

    @patch("accounts.views.generate_ai_response")
    def test_forget_command_protects_history(self, ai):

        self.create_memory()

        old = self.create_history()

        response = self.send(
            "Forget that I like football"
        )

        old.refresh_from_db()

        self.assertEqual(response.status_code, 201)

        self.assertTrue(old.excluded_from_ai_context)

        self.assertEqual(
            old.content,
            "I like football",
        )

        ai.assert_not_called()

    @patch("accounts.views.generate_ai_response")
    def test_invalidation_through_endpoint(self, ai):

        memory = self.create_memory()

        old = self.create_history()

        response = self.send(
            "I no longer like football"
        )

        old.refresh_from_db()

        self.assertEqual(response.status_code, 201)

        self.assertTrue(old.excluded_from_ai_context)

        self.assertFalse(
            CompanionMemory.objects.filter(
                pk=memory.pk
            ).exists()
        )

        ai.assert_not_called()

    @patch("accounts.views.generate_ai_response")
    def test_replacement_through_endpoint(self, ai):

        self.create_memory()

        old = self.create_history()

        response = self.send(
            "I used to like football, but now I like basketball"
        )

        old.refresh_from_db()

        self.assertEqual(response.status_code, 201)

        self.assertTrue(old.excluded_from_ai_context)

        self.assertFalse(
            CompanionMemory.objects.filter(
                user=self.user,
                content__iexact="I like football",
            ).exists()
        )

        self.assertTrue(
            CompanionMemory.objects.filter(
                user=self.user,
                content__iexact="I like basketball",
            ).exists()
        )

        ai.assert_not_called()

    @patch("accounts.views.generate_ai_response")
    def test_cross_companion_history_protection(self, ai):

        self.create_memory()

        second = Conversation.objects.create(
            user=self.user,
            companion="Male Friend",
        )

        old = self.create_history(
            conversation=second
        )

        response = self.send(
            "Forget that I like football"
        )

        old.refresh_from_db()

        self.assertEqual(response.status_code, 201)

        self.assertTrue(old.excluded_from_ai_context)

    @patch("accounts.views.generate_ai_response")
    def test_other_user_history_untouched(self, ai):

        self.create_memory()

        other = User.objects.create_user(
            username="other_memory_endpoint_user"
        )

        conversation = Conversation.objects.create(
            user=other,
            companion="AI Assistant",
        )

        old = self.create_history(
            conversation=conversation
        )

        response = self.send(
            "Forget that I like football"
        )

        old.refresh_from_db()

        self.assertEqual(response.status_code, 201)

        self.assertFalse(old.excluded_from_ai_context)

    @patch("accounts.views.generate_ai_response")
    def test_missing_memory_does_not_claim_success(self, ai):

        response = self.send(
            "Forget that I like football"
        )

        self.assertEqual(response.status_code, 201)

        assistant = self.conversation.messages.filter(
            role="assistant"
        ).latest("id")

        self.assertIn(
            "couldn't find",
            assistant.content.lower(),
        )

        ai.assert_not_called()

    @patch("accounts.views.generate_ai_response")
    def test_unrelated_history_preserved(self, ai):

        self.create_memory()

        unrelated = self.create_history(
            "I enjoy programming"
        )

        response = self.send(
            "Forget that I like football"
        )

        unrelated.refresh_from_db()

        self.assertEqual(response.status_code, 201)

        self.assertFalse(
            unrelated.excluded_from_ai_context
        )

    @patch("accounts.views.generate_ai_response")
    def test_prepared_ai_payload_excludes_forgotten_text(self, ai):

        self.create_memory()

        self.create_history()

        response = self.send(
            "Forget that I like football"
        )

        self.assertEqual(response.status_code, 201)

        self.create_history(
            "Hello Buddy"
        )

        history = get_ai_history(
            self.conversation,
            limit=50,
        )

        payload = prepare_api_messages(history)

        serialized = json.dumps(payload).lower()

        self.assertNotIn(
            "i like football",
            serialized,
        )

        self.assertIn(
            "hello buddy",
            serialized,
        )

    @patch("accounts.views.generate_ai_response")
    def test_forgotten_memory_excluded_from_context(self, ai):

        self.create_memory()

        response = self.send(
            "Forget that I like football"
        )

        self.assertEqual(response.status_code, 201)

        memories = build_memory_context(
            user=self.user,
            latest_message="What do you remember about me?",
            limit=20,
        )

        self.assertNotIn(
            "i like football",
            json.dumps(memories).lower(),
        )

    @patch("accounts.views.generate_ai_response")
    def test_privacy_applies_to_every_plan(self, ai):

        for plan in ("free", "standard", "premium"):

            with self.subTest(plan=plan):

                self.set_plan(plan)

                memory = self.create_memory()

                old = self.create_history()

                response = self.send(
                    "Forget that I like football"
                )

                old.refresh_from_db()

                self.assertEqual(
                    response.status_code,
                    201,
                )

                self.assertTrue(
                    old.excluded_from_ai_context
                )

                self.assertFalse(
                    CompanionMemory.objects.filter(
                        pk=memory.pk
                    ).exists()
                )

        ai.assert_not_called()

    @override_settings(ANTHROPIC_API_KEY="")
    @patch("accounts.views.generate_response")
    def test_memory_command_bypasses_fallback(self, fallback):

        self.create_memory()

        response = self.send(
            "Forget that I like football"
        )

        self.assertEqual(response.status_code, 201)

        fallback.assert_not_called()

    @patch("accounts.views.get_secure_image_url")
    @patch("accounts.views.upload_chat_image")
    @patch("accounts.views.validate_image")
    @patch("accounts.views.generate_ai_response")
    def test_mixed_memory_command_bypasses_provider(
        self,
        ai,
        validate,
        upload,
        secure_url,
    ):

        self.create_memory()

        validate.return_value = "png"

        upload.return_value = {
            "public_id": "test-image",
            "format": "png",
        }

        secure_url.return_value = (
            "https://example.com/test-image.png"
        )

        image = SimpleUploadedFile(
            "test.png",
            b"mock-image-content",
            content_type="image/png",
        )

        request = self.factory.post(
            "/test/",
            {
                "content": "Forget that I like football",
                "image": image,
            },
        )

        request.user = self.user
        request._dont_enforce_csrf_checks = True

        response = send_message(
            request,
            self.conversation.pk,
        )

        self.assertEqual(response.status_code, 201)

        ai.assert_not_called()

        self.assertFalse(
            CompanionMemory.objects.filter(
                user=self.user,
                content__iexact="I like football",
            ).exists()
        )

        assistant = self.conversation.messages.filter(
            role="assistant"
        ).latest("id")

        self.assertIn(
            "send your image separately",
            assistant.content.lower(),
        )

    @patch("accounts.views.generate_ai_response")
    def test_failed_response_refunds_usage(self, ai):

        ai.side_effect = RuntimeError(
            "Simulated AI failure"
        )

        response = self.send("Hello Buddy")

        self.profile.refresh_from_db()

        self.assertEqual(response.status_code, 500)

        self.assertEqual(
            self.profile.messages_used,
            0,
        )

        self.assertEqual(
            self.conversation.messages.count(),
            0,
        )
