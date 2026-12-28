import json
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import Mock, patch

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .companion_policy import (
    CAPABILITIES, ROLE_SKILLS, capability_instructions, effective_tier,
    get_capabilities, get_model,
)
from .models import Conversation, Message, Profile
from .views import AVAILABLE_COMPANIONS


@override_settings(
    ANTHROPIC_API_KEY="mock-key",
    ANTHROPIC_MODEL="existing-model",
    ANTHROPIC_FREE_MODEL="free-model",
    ANTHROPIC_STANDARD_MODEL="standard-model",
    ANTHROPIC_PREMIUM_MODEL="premium-model",
)
class CompanionTierTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="tier-user")
        self.profile = Profile.objects.create(
            user=self.user, selected_companions=["AI Assistant"],
            active_companion="AI Assistant",
        )
        self.client.force_login(self.user)
        self.conversation = Conversation.objects.create(
            user=self.user, companion="AI Assistant",
        )
        self.url = reverse("send_message", args=[self.conversation.id])

    def plan(self, tier, status="active", days=7):
        self.profile.plan = tier
        self.profile.subscription_status = status
        self.profile.subscription_expires_at = timezone.now() + timedelta(days=days)
        self.profile.save()

    def send(self, text="Help me plan a website launch", **extra):
        return self.client.post(
            self.url, json.dumps({"content": text, **extra}),
            content_type="application/json",
        )

    def test_role_coverage_and_distinct_specialties(self):
        self.assertEqual(set(AVAILABLE_COMPANIONS), set(ROLE_SKILLS))
        self.assertEqual(len({value[0] for value in ROLE_SKILLS.values()}), 10)
        for tier in ("free", "standard", "premium"):
            self.plan(tier)
            for role, (focus, standard, premium) in ROLE_SKILLS.items():
                self.profile.active_companion = role
                prompt = capability_instructions(self.profile)
                self.assertIn(focus, prompt)
                self.assertEqual(standard in prompt, tier != "free")
                self.assertEqual(premium in prompt, tier == "premium")
                self.assertIn("safety", prompt)

    def test_tier_models_fall_back_to_existing_configuration(self):
        with override_settings(
            ANTHROPIC_FREE_MODEL=None, ANTHROPIC_STANDARD_MODEL=None,
            ANTHROPIC_PREMIUM_MODEL=None,
        ):
            for tier in CAPABILITIES:
                self.plan(tier)
                self.assertEqual(get_model(get_capabilities(self.profile)), "existing-model")

    def test_entitlements_fail_closed(self):
        for tier, status, days, expected in (
            ("premium", "active", 7, "premium"),
            ("premium", "cancelled", 7, "premium"),
            ("premium", "active", -1, "free"),
            ("standard", "pending", 7, "free"),
            ("premium", "expired", 7, "free"),
            ("unrecognized", "active", 7, "free"),
            ("free", "active", 7, "free"),
        ):
            with self.subTest(tier=tier, status=status, days=days):
                self.plan(tier, status, days)
                self.assertEqual(effective_tier(self.profile), expected)
        self.plan("premium")
        self.profile.subscription_expires_at = None
        self.assertEqual(effective_tier(self.profile), "free")

    @patch("accounts.ai_engine.get_relevant_memories", return_value=[])
    @patch("accounts.ai_engine.get_anthropic_client")
    def test_chat_api_applies_tier_in_anthropic_path(self, make_client, memories):
        provider = Mock()
        make_client.return_value = provider
        provider.messages.create.return_value = SimpleNamespace(
            content=[SimpleNamespace(type="text", text="Mock response")],
            model="mock-model", usage=SimpleNamespace(input_tokens=10, output_tokens=5),
        )
        for index in range(45):
            Message.objects.create(
                conversation=self.conversation,
                role="user" if index % 2 == 0 else "assistant",
                content=f"history {index}",
            )
        for tier in ("free", "standard", "premium"):
            with self.subTest(tier=tier):
                self.plan(tier)
                response = self.send(plan="premium")
                self.assertEqual(response.status_code, 201, response.content)
                request = provider.messages.create.call_args.kwargs
                policy = CAPABILITIES[tier]
                self.assertEqual(request["model"], f"{tier}-model")
                self.assertEqual(request["max_tokens"], policy.max_tokens)
                self.assertEqual(len(request["messages"]), policy.history_messages)
                self.assertEqual(request["messages"][-1]["content"], "Help me plan a website launch")
                self.assertIn(f"Tier: {tier.title()}", request["system"])
                self.assertEqual(memories.call_args.kwargs["limit"], policy.memory_items)
                self.assertEqual(response.json()["assistant_message"]["content"], "Mock response")

        # Expiry is enforced at the real chat endpoint, not just in a prompt.
        self.plan("premium", days=-1)
        response = self.send(plan="premium")
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(provider.messages.create.call_args.kwargs["model"], "free-model")
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.plan, "free")

    @override_settings(ANTHROPIC_API_KEY="")
    def test_chat_api_rule_based_path(self):
        for tier in ("free", "standard", "premium"):
            with self.subTest(tier=tier):
                self.plan(tier)
                response = self.send(plan="premium")
                self.assertEqual(response.status_code, 201, response.content)
                text = response.json()["assistant_message"]["content"]
                self.assertEqual("Here's the process" in text, tier != "free")
                self.assertEqual("For a deeper review" in text, tier == "premium")
                if tier != "free":
                    self.assertIn("prioritized steps", text)

        self.plan("premium", days=-1)
        response = self.send(plan="premium")
        self.assertEqual(response.status_code, 201, response.content)
        self.assertNotIn("For a deeper review", response.json()["assistant_message"]["content"])

    @override_settings(ANTHROPIC_API_KEY="")
    def test_casual_conversation_is_not_replaced_with_planning(self):
        self.plan("premium")
        response = self.send("hello")
        self.assertEqual(response.status_code, 201, response.content)
        self.assertNotIn("Here's the process", response.json()["assistant_message"]["content"])
