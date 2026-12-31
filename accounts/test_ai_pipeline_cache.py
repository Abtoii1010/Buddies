from types import SimpleNamespace
from unittest.mock import patch

from django.test import SimpleTestCase, override_settings

from accounts.ai_engine import generate_ai_response


class AIPipelineCacheTests(SimpleTestCase):

    def run_pipeline(self, enabled):

        profile = SimpleNamespace(
            user_id=1,
            user=SimpleNamespace(id=1),
            active_companion="AI Assistant",
        )

        conversation = SimpleNamespace(
            id=100,
            pk=100,
            user_id=1,
            companion="AI Assistant",
        )

        stable_prompt = "Stable companion safety and expertise"
        dynamic_prompt = "Preferred communication style"

        response = SimpleNamespace(
            id="test-response",
            model="test-model",
            content=[
                SimpleNamespace(
                    type="text",
                    text="Hello! How can I help?",
                )
            ],
            usage=SimpleNamespace(
                input_tokens=100,
                output_tokens=20,
                cache_creation_input_tokens=0,
                cache_read_input_tokens=4000,
            ),
        )

        with override_settings(
            AI_PROMPT_CACHING_ENABLED=enabled,
            AI_USAGE_TRACKING_ENABLED=True,
        ):

            with (
                patch(
                    "accounts.ai_engine.get_anthropic_client"
                ) as client,

                patch(
                    "accounts.ai_engine.can_access_companion",
                    return_value=True,
                ),

                patch(
                    "accounts.ai_engine.get_effective_ai_plan",
                    return_value="premium",
                ),

                patch(
                    "accounts.ai_engine.build_companion_configuration",
                    return_value={
                        "model": "test-model",
                        "max_tokens": 1200,
                        "history_limit": 50,
                        "memory_limit": 20,
                        "companion_type": "AI Assistant",
                        "intelligence": "Expert",
                        "system_prompt": stable_prompt,
                    },
                ),

                patch(
                    "accounts.ai_engine.get_ai_history",
                    return_value=[
                        {
                            "role": "user",
                            "content": "Hello Buddy",
                        }
                    ],
                ),

                patch(
                    "accounts.ai_engine.build_memory_context",
                    return_value=["Synthetic private memory"],
                ),

                patch(
                    "accounts.ai_engine.build_companion_instructions",
                    return_value=(
                        stable_prompt,
                        dynamic_prompt,
                    ),
                ),

                patch(
                    "accounts.ai_engine.build_personalized_context",
                    return_value="Synthetic private memory",
                ),

                patch(
                    "accounts.goal_integration.prepare_goal_intelligence",
                    return_value={
                        "instructions": "Dynamic goal instructions",
                        "context": "Synthetic private goal",
                        "goals_used": 1,
                    },
                ),

                patch(
                    "accounts.goal_integration.safely_process_goal_activity",
                    return_value={
                        "recognized_goals": [],
                        "progress_events": [],
                    },
                ),

                patch(
                    "accounts.ai_engine.track_ai_usage"
                ) as tracker,
            ):

                create = client.return_value.messages.create
                create.return_value = response

                result = generate_ai_response(
                    profile,
                    conversation,
                )

                create.assert_called_once()
                tracker.assert_called_once()

                return (
                    result,
                    create.call_args.kwargs,
                    tracker.call_args.kwargs,
                )

    def test_caching_enabled(self):

        result, request, usage = self.run_pipeline(True)

        self.assertIsInstance(request["system"], list)

        self.assertEqual(
            request["system"][0]["cache_control"]["type"],
            "ephemeral",
        )

    def test_caching_disabled(self):

        result, request, usage = self.run_pipeline(False)

        self.assertIsInstance(request["system"], str)

    def test_dynamic_instructions_not_cached(self):

        result, request, usage = self.run_pipeline(True)

        self.assertNotIn(
            "cache_control",
            request["system"][1],
        )

        self.assertIn(
            "Dynamic goal instructions",
            request["system"][1]["text"],
        )

    def test_private_context_outside_cached_prompt(self):

        result, request, usage = self.run_pipeline(True)

        cached = request["system"][0]["text"]

        self.assertNotIn("Synthetic private memory", cached)
        self.assertNotIn("Synthetic private goal", cached)

        self.assertIn(
            "Synthetic private memory",
            str(request["messages"]),
        )

        self.assertIn(
            "Synthetic private goal",
            str(request["messages"]),
        )

    def test_cache_usage_forwarded(self):

        result, request, usage = self.run_pipeline(True)

        self.assertEqual(
            usage["cache_read_input_tokens"],
            4000,
        )

        self.assertEqual(
            usage["cache_creation_input_tokens"],
            0,
        )

    def test_subscription_token_limit_preserved(self):

        result, request, usage = self.run_pipeline(True)

        self.assertEqual(request["max_tokens"], 1200)

    def test_model_preserved(self):

        result, request, usage = self.run_pipeline(True)

        self.assertEqual(request["model"], "test-model")

    def test_response_preserved(self):

        result, request, usage = self.run_pipeline(True)

        self.assertEqual(
            result["text"],
            "Hello! How can I help?",
        )

        self.assertEqual(result["plan"], "premium")
        self.assertEqual(result["intelligence"], "Expert")
