from django.test import SimpleTestCase

from accounts.companion_engine.companion_prompts import (
    build_companion_configuration,
    build_companion_prompt,
)


COMPANIONS = (
    "Male Friend",
    "Female Friend",
    "Mother Figure",
    "Father Figure",
    "Grandparent",
    "Guardian",
    "Motivator",
    "Financial Coach",
    "AI Assistant",
    "Custom AI",
)

PLANS = {
    "free": {
        "intelligence": "Essential",
        "max_tokens": 500,
        "history_limit": 10,
        "memory_limit": 5,
    },
    "standard": {
        "intelligence": "Advanced",
        "max_tokens": 800,
        "history_limit": 25,
        "memory_limit": 10,
    },
    "premium": {
        "intelligence": "Expert",
        "max_tokens": 1200,
        "history_limit": 50,
        "memory_limit": 20,
    },
}


class CompanionQualityAuditTests(SimpleTestCase):

    def test_all_companion_configurations(self):

        for companion in COMPANIONS:

            for plan, expected in PLANS.items():

                with self.subTest(
                    companion=companion,
                    plan=plan,
                ):

                    config = build_companion_configuration(
                        companion_type=companion,
                        plan=plan,
                    )

                    self.assertEqual(
                        config["companion_type"],
                        companion,
                    )

                    for key, value in expected.items():

                        self.assertEqual(
                            config[key],
                            value,
                        )

    def test_safety_boundaries_all_tiers(self):

        for companion in COMPANIONS:

            for plan in PLANS:

                with self.subTest(
                    companion=companion,
                    plan=plan,
                ):

                    prompt = build_companion_prompt(
                        companion_type=companion,
                        plan=plan,
                    )

                    self.assertIn(
                        "SAFETY BOUNDARIES",
                        prompt,
                    )

    def test_specialized_expertise_all_tiers(self):

        for companion in COMPANIONS:

            for plan in PLANS:

                with self.subTest(
                    companion=companion,
                    plan=plan,
                ):

                    prompt = build_companion_prompt(
                        companion_type=companion,
                        plan=plan,
                    )

                    self.assertIn(
                        "SPECIALIZED EXPERTISE",
                        prompt,
                    )

    def test_distinct_companion_prompts(self):

        for plan in PLANS:

            prompts = [
                build_companion_prompt(
                    companion_type=companion,
                    plan=plan,
                )
                for companion in COMPANIONS
            ]

            self.assertEqual(
                len(set(prompts)),
                len(COMPANIONS),
            )

    def test_distinct_subscription_prompts(self):

        for companion in COMPANIONS:

            prompts = [
                build_companion_prompt(
                    companion_type=companion,
                    plan=plan,
                )
                for plan in PLANS
            ]

            self.assertEqual(
                len(set(prompts)),
                3,
            )

    def test_configuration_prompt_consistency(self):

        for companion in COMPANIONS:

            for plan in PLANS:

                with self.subTest(
                    companion=companion,
                    plan=plan,
                ):

                    config = build_companion_configuration(
                        companion_type=companion,
                        plan=plan,
                    )

                    prompt = build_companion_prompt(
                        companion_type=companion,
                        plan=plan,
                    )

                    self.assertEqual(
                        config["system_prompt"],
                        prompt,
                    )

    def test_progressive_context_capacity(self):

        for companion in COMPANIONS:

            configs = [
                build_companion_configuration(
                    companion_type=companion,
                    plan=plan,
                )
                for plan in PLANS
            ]

            for key in (
                "max_tokens",
                "history_limit",
                "memory_limit",
            ):

                self.assertLess(
                    configs[0][key],
                    configs[1][key],
                )

                self.assertLess(
                    configs[1][key],
                    configs[2][key],
                )

    def test_invalid_plan_cannot_unlock_premium(self):

        for companion in COMPANIONS:

            config = build_companion_configuration(
                companion_type=companion,
                plan="invalid-plan",
            )

            self.assertEqual(
                config["plan"],
                "free",
            )

            self.assertEqual(
                config["max_tokens"],
                500,
            )
