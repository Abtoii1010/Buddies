from django.test import SimpleTestCase
from .companion_engine.companion_prompts import (
    ROLE_PRACTICES, TIER_PRACTICES, build_companion_prompt,
    build_companion_practices,
)

class CompanionPracticeTests(SimpleTestCase):
    def test_all_roles_and_plans(self):
        self.assertEqual(len(ROLE_PRACTICES), 10)
        for role, practice in ROLE_PRACTICES.items():
            for plan, tier in TIER_PRACTICES.items():
                with self.subTest(role=role, plan=plan):
                    prompt = build_companion_prompt(role, plan)
                    self.assertIn(practice, prompt)
                    self.assertIn(tier, prompt)
                    self.assertIn("never encourage exclusivity", prompt)

    def test_unknown_values_use_safe_defaults(self):
        self.assertEqual(
            build_companion_practices("unknown", "unknown"),
            build_companion_practices("AI Assistant", "free"),
        )
