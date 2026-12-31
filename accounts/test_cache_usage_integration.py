from decimal import Decimal

from django.test import TestCase, override_settings

from accounts.cost_tracker import track_ai_usage
from accounts.usage_models import AIUsageRecord
from accounts.usage_analytics import get_usage_summary


@override_settings(
    ANTHROPIC_MODEL_PRICING={
        "test-model": {
            "input": "1",
            "output": "5",
            "cache_creation": "1.25",
            "cache_read": "0.10",
        }
    },
    AI_COST_USD_TO_NGN="1500",
)
class CacheUsageIntegrationTests(TestCase):

    def record(self, creation=0, read=0, response_id="test-1"):

        return track_ai_usage(
            user_id=None,
            conversation_id=None,
            plan="premium",
            companion_type="AI Assistant",
            model="test-model",
            input_tokens=23,
            output_tokens=23,
            cache_creation_input_tokens=creation,
            cache_read_input_tokens=read,
            provider_response_id=response_id,
        )

    def test_cache_creation_saved(self):

        self.record(creation=4959)

        record = AIUsageRecord.objects.get()

        self.assertEqual(
            record.cache_creation_input_tokens,
            4959,
        )

    def test_cache_read_saved(self):

        self.record(read=4959)

        record = AIUsageRecord.objects.get()

        self.assertEqual(
            record.cache_read_input_tokens,
            4959,
        )

    def test_total_tokens(self):

        self.record(read=4959)

        record = AIUsageRecord.objects.get()

        self.assertEqual(record.total_tokens, 5005)

    def test_cache_creation_cost(self):

        self.record(creation=4959)

        record = AIUsageRecord.objects.get()

        self.assertEqual(
            record.total_cost_usd,
            Decimal("0.00633675"),
        )

    def test_cache_read_cost(self):

        self.record(read=4959)

        record = AIUsageRecord.objects.get()

        self.assertEqual(
            record.total_cost_usd,
            Decimal("0.00063390"),
        )

    def test_cache_read_cheaper_than_creation(self):

        first = self.record(
            creation=4959,
            response_id="first",
        )

        second = self.record(
            read=4959,
            response_id="second",
        )

        self.assertLess(
            second["total_cost_usd"],
            first["total_cost_usd"],
        )

    def test_duplicate_prevention(self):

        self.record(read=4959)
        self.record(read=4959)

        self.assertEqual(
            AIUsageRecord.objects.count(),
            1,
        )

    def test_analytics_integration(self):

        self.record(
            creation=4959,
            response_id="first",
        )

        self.record(
            read=4959,
            response_id="second",
        )

        summary = get_usage_summary()

        self.assertEqual(
            summary["cache_hit_rate"],
            50,
        )

        self.assertEqual(
            summary["total_cache_read_input_tokens"],
            4959,
        )

        self.assertEqual(
            summary["total_cache_creation_input_tokens"],
            4959,
        )
