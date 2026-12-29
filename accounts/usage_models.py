from decimal import Decimal

from django.conf import settings
from django.db import models
from django.core.validators import MinValueValidator


# ==========================================
# AI USAGE RECORD
# ==========================================

class AIUsageRecord(models.Model):

    PLAN_CHOICES = [
        ("free", "Free"),
        ("standard", "Standard"),
        ("premium", "Premium"),
    ]

    # ======================================
    # USER AND CONVERSATION
    # ======================================

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ai_usage_records",
    )

    conversation = models.ForeignKey(
        "accounts.Conversation",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ai_usage_records",
    )

    # ======================================
    # SUBSCRIPTION AND COMPANION
    # ======================================

    plan = models.CharField(
        max_length=20,
        choices=PLAN_CHOICES,
        default="free",
    )

    companion_type = models.CharField(
        max_length=100,
        default="AI Assistant",
    )

    # ======================================
    # AI PROVIDER
    # ======================================

    provider = models.CharField(
        max_length=50,
        default="anthropic",
    )

    model = models.CharField(
        max_length=150,
    )

    provider_response_id = models.CharField(
        max_length=255,
        unique=True,
        null=True,
        blank=True,
    )

    # ======================================
    # TOKEN USAGE
    # ======================================

    input_tokens = models.PositiveBigIntegerField(
        default=0,
    )

    output_tokens = models.PositiveBigIntegerField(
        default=0,
    )

    total_tokens = models.PositiveBigIntegerField(
        default=0,
    )

    # Reserved for future prompt caching.

    cache_creation_input_tokens = (
        models.PositiveBigIntegerField(default=0)
    )

    cache_read_input_tokens = (
        models.PositiveBigIntegerField(default=0)
    )

    # ======================================
    # ESTIMATED AI COSTS
    # ======================================

    input_cost_usd = models.DecimalField(
        max_digits=18,
        decimal_places=8,
        null=True,
        blank=True,
        validators=[
            MinValueValidator(Decimal("0"))
        ],
    )

    output_cost_usd = models.DecimalField(
        max_digits=18,
        decimal_places=8,
        null=True,
        blank=True,
        validators=[
            MinValueValidator(Decimal("0"))
        ],
    )

    total_cost_usd = models.DecimalField(
        max_digits=18,
        decimal_places=8,
        null=True,
        blank=True,
        validators=[
            MinValueValidator(Decimal("0"))
        ],
    )

    total_cost_ngn = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[
            MinValueValidator(Decimal("0"))
        ],
    )

    pricing_available = models.BooleanField(
        default=False,
    )

    # ======================================
    # TIMESTAMPS
    # ======================================

    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
    )

    # ======================================
    # DATABASE CONFIGURATION
    # ======================================

    class Meta:

        ordering = ["-created_at"]

        verbose_name = "AI Usage Record"

        verbose_name_plural = "AI Usage Records"

        indexes = [

            models.Index(
                fields=["plan", "created_at"],
                name="ai_usage_plan_date_idx",
            ),

            models.Index(
                fields=["companion_type", "created_at"],
                name="ai_usage_comp_date_idx",
            ),

            models.Index(
                fields=["model", "created_at"],
                name="ai_usage_model_date_idx",
            ),

            models.Index(
                fields=["user", "created_at"],
                name="ai_usage_user_date_idx",
            ),
        ]

    # ======================================
    # DISPLAY
    # ======================================

    def __str__(self):

        return (
            f"{self.plan} | "
            f"{self.companion_type} | "
            f"{self.model} | "
            f"{self.total_tokens} tokens"
        )