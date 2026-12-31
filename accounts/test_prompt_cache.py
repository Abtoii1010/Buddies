from django.test import SimpleTestCase, override_settings

from accounts.prompt_cache import (
    is_prompt_caching_enabled,
    build_system_payload,
)


class PromptCacheTests(SimpleTestCase):

    @override_settings(AI_PROMPT_CACHING_ENABLED=False)
    def test_disabled(self):

        self.assertFalse(
            is_prompt_caching_enabled()
        )

    @override_settings(AI_PROMPT_CACHING_ENABLED=True)
    def test_enabled(self):

        self.assertTrue(
            is_prompt_caching_enabled()
        )

    @override_settings(AI_PROMPT_CACHING_ENABLED=False)
    def test_disabled_returns_string(self):

        result = build_system_payload(
            "Stable instructions",
            "Dynamic instructions",
        )

        self.assertEqual(
            result,
            "Stable instructions\n\nDynamic instructions",
        )

    @override_settings(AI_PROMPT_CACHING_ENABLED=True)
    def test_enabled_returns_blocks(self):

        result = build_system_payload(
            "Stable instructions",
            "Dynamic instructions",
        )

        self.assertIsInstance(result, list)
        self.assertEqual(len(result), 2)

    @override_settings(AI_PROMPT_CACHING_ENABLED=True)
    def test_stable_prompt_cached(self):

        result = build_system_payload(
            "Stable instructions"
        )

        self.assertEqual(
            result[0]["cache_control"]["type"],
            "ephemeral",
        )

    @override_settings(AI_PROMPT_CACHING_ENABLED=True)
    def test_cache_duration(self):

        result = build_system_payload(
            "Stable instructions"
        )

        self.assertEqual(
            result[0]["cache_control"]["ttl"],
            "5m",
        )

    @override_settings(AI_PROMPT_CACHING_ENABLED=True)
    def test_dynamic_prompt_not_cached(self):

        result = build_system_payload(
            "Stable instructions",
            "Private user context",
        )

        self.assertNotIn(
            "cache_control",
            result[1],
        )

    @override_settings(AI_PROMPT_CACHING_ENABLED=True)
    def test_stable_content_preserved(self):

        result = build_system_payload(
            "Safety boundaries and expertise"
        )

        self.assertEqual(
            result[0]["text"],
            "Safety boundaries and expertise",
        )

    @override_settings(AI_PROMPT_CACHING_ENABLED=True)
    def test_empty_dynamic_prompt(self):

        result = build_system_payload(
            "Stable instructions",
            "",
        )

        self.assertEqual(len(result), 1)

    @override_settings(AI_PROMPT_CACHING_ENABLED=True)
    def test_empty_stable_prompt(self):

        result = build_system_payload(
            "",
            "Dynamic instructions",
        )

        self.assertEqual(len(result), 1)

        self.assertNotIn(
            "cache_control",
            result[0],
        )

    @override_settings(AI_PROMPT_CACHING_ENABLED=True)
    def test_empty_payload(self):

        self.assertEqual(
            build_system_payload("", ""),
            [],
        )

    @override_settings(AI_PROMPT_CACHING_ENABLED=False)
    def test_disabled_stable_only(self):

        self.assertEqual(
            build_system_payload("Stable instructions"),
            "Stable instructions",
        )
