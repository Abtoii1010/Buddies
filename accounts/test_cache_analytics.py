from django.test import TestCase

from accounts.usage_models import AIUsageRecord

from accounts.usage_analytics import (
    get_usage_summary,
    get_plan_usage,
    get_companion_usage,
    get_model_usage,
)


class CacheAnalyticsTests(TestCase):

    def create_record(
        self,
        input_tokens=1000,
        output_tokens=500,
        cache_creation=0,
        cache_read=0,
        plan="free",
    ):

        return AIUsageRecord.objects.create(
            plan=plan,
            companion_type="AI Assistant",
            model="test-model",
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cache_creation_input_tokens=cache_creation,
            cache_read_input_tokens=cache_read,
            total_tokens=(
                input_tokens
                + output_tokens
                + cache_creation
                + cache_read
            ),
        )

    def test_empty_analytics(self):
        result = get_usage_summary()
        self.assertEqual(result["cache_hit_rate"], 0)
        self.assertEqual(result["cached_input_percentage"], 0)

    def test_uncached_request(self):
        self.create_record()
        result = get_usage_summary()
        self.assertEqual(result["cache_hit_requests"], 0)

    def test_cache_creation_tokens(self):
        self.create_record(cache_creation=3000)
        result = get_usage_summary()
        self.assertEqual(
            result["total_cache_creation_input_tokens"],
            3000,
        )

    def test_cache_read_tokens(self):
        self.create_record(cache_read=3000)
        result = get_usage_summary()
        self.assertEqual(
            result["total_cache_read_input_tokens"],
            3000,
        )

    def test_cache_hit_requests(self):
        self.create_record(cache_read=3000)
        result = get_usage_summary()
        self.assertEqual(result["cache_hit_requests"], 1)

    def test_cache_write_requests(self):
        self.create_record(cache_creation=3000)
        result = get_usage_summary()
        self.assertEqual(result["cache_write_requests"], 1)

    def test_effective_input_tokens(self):
        self.create_record(
            cache_creation=2000,
            cache_read=3000,
        )
        result = get_usage_summary()
        self.assertEqual(
            result["total_effective_input_tokens"],
            6000,
        )

    def test_cache_hit_rate(self):
        self.create_record()
        self.create_record(cache_read=3000)
        result = get_usage_summary()
        self.assertEqual(result["cache_hit_rate"], 50)

    def test_cached_input_percentage(self):
        self.create_record(cache_read=3000)
        result = get_usage_summary()
        self.assertEqual(
            result["cached_input_percentage"],
            75,
        )

    def test_total_tokens_preserved(self):
        self.create_record(cache_read=3000)
        result = get_usage_summary()
        self.assertEqual(result["total_tokens"], 4500)

    def test_plan_analytics(self):
        self.create_record(plan="premium", cache_read=3000)
        result = get_plan_usage()[0]
        self.assertEqual(result["plan"], "premium")
        self.assertEqual(result["cache_hit_rate"], 100)

    def test_companion_analytics(self):
        self.create_record(cache_read=3000)
        result = get_companion_usage()[0]
        self.assertEqual(result["cache_hit_requests"], 1)

    def test_model_analytics(self):
        self.create_record(cache_read=3000)
        result = get_model_usage()[0]
        self.assertEqual(result["cache_hit_requests"], 1)
