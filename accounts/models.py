from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.validators import MinValueValidator
from decimal import Decimal


# ==========================================
# USER PROFILE
# ==========================================

class Profile(models.Model):

    PLAN_CHOICES = [
        ("free", "Free"),
        ("standard", "Standard"),
        ("premium", "Premium"),
    ]

    SUBSCRIPTION_STATUS_CHOICES = [
        ("free", "Free"),
        ("active", "Active"),
        ("expired", "Expired"),
        ("cancelled", "Cancelled"),
        ("pending", "Pending"),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="profile"
    )

    # PERSONAL INFORMATION

    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=20, blank=True)

    # COMPANION SETTINGS

    selected_companions = models.JSONField(default=list, blank=True)

    active_companion = models.CharField(
        max_length=100,
        blank=True,
        default=""
    )

    companion_settings = models.JSONField(default=dict, blank=True)

    # COMPANION REPLACEMENT TRACKING

    companion_replacements_used = models.PositiveIntegerField(default=0)

    companion_replacement_month = models.DateField(null=True, blank=True)

    # LEGACY COMPANION SETTINGS

    companion_name = models.CharField(max_length=100, blank=True)
    companion_personality = models.JSONField(default=list, blank=True)
    communication_style = models.CharField(max_length=100, blank=True)
    custom_instructions = models.TextField(blank=True)

    # SUBSCRIPTION

    plan = models.CharField(
        max_length=20,
        choices=PLAN_CHOICES,
        default="free"
    )

    subscription_status = models.CharField(
        max_length=20,
        choices=SUBSCRIPTION_STATUS_CHOICES,
        default="free"
    )

    subscription_started_at = models.DateTimeField(
        null=True,
        blank=True
    )

    subscription_expires_at = models.DateTimeField(
        null=True,
        blank=True
    )

    # BILLING INFORMATION

    subscription_currency = models.CharField(
        max_length=10,
        blank=True,
        default=""
    )

    subscription_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00")
    )

    # CANCELLATION INFORMATION

    cancel_at_period_end = models.BooleanField(default=False)

    subscription_cancelled_at = models.DateTimeField(
        null=True,
        blank=True
    )

    # PAYSTACK REFERENCES

    paystack_customer_code = models.CharField(
        max_length=100,
        blank=True,
        default=""
    )

    paystack_subscription_code = models.CharField(
        max_length=150,
        blank=True,
        default=""
    )

    paystack_email_token = models.CharField(
        max_length=255,
        blank=True,
        default=""
    )

    paystack_plan_code = models.CharField(
        max_length=150,
        blank=True,
        default=""
    )

    # DAILY MESSAGE USAGE

    messages_used = models.PositiveIntegerField(default=0)

    usage_date = models.DateField(default=timezone.localdate)

    # MONTHLY VOICE USAGE

    voice_minutes_used = models.PositiveIntegerField(default=0)

    voice_usage_month = models.DateField(default=timezone.localdate)

    # ACCOUNT CREATION

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.email}'s Profile"


# ==========================================
# CONVERSATIONS
# ==========================================

class Conversation(models.Model):

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="conversations"
    )

    companion = models.CharField(
        max_length=100,
        blank=True,
        default="",
        db_index=True
    )

    title = models.CharField(
        max_length=200,
        default="New Conversation"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return (
            f"{self.user.email} - "
            f"{self.companion} - "
            f"{self.title}"
        )

    class Meta:
        ordering = ["-updated_at"]


# ==========================================
# MESSAGES
# ==========================================

class Message(models.Model):

    ROLE_CHOICES = [
        ("user", "User"),
        ("assistant", "Assistant"),
    ]

    MESSAGE_TYPE_CHOICES = [
        ("text", "Text"),
        ("image", "Image"),
        ("mixed", "Text and Image"),
    ]

    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name="messages"
    )

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES
    )

    content = models.TextField(blank=True, default="")

    excluded_from_ai_context = models.BooleanField(
        default=False,
        db_index=True,
    )


    image_public_id = models.CharField(
        max_length=255,
        blank=True,
        default=""
    )

    image_format = models.CharField(
        max_length=20,
        blank=True,
        default=""
    )

    message_type = models.CharField(
        max_length=20,
        choices=MESSAGE_TYPE_CHOICES,
        default="text"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.role}: {self.content[:40]}"

    class Meta:
        ordering = ["created_at"]


# ==========================================
# COMPANION MEMORY
# ==========================================

class CompanionMemory(models.Model):

    MEMORY_TYPES = [
        ("interest", "Interest"),
        ("goal", "Goal"),
        ("personal", "Personal Information"),
        ("situation", "Ongoing Situation"),
        ("preference", "Preference"),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="companion_memories"
    )

    memory_type = models.CharField(
        max_length=30,
        choices=MEMORY_TYPES,
        default="personal"
    )

    content = models.TextField()

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username}: {self.content[:40]}"

    class Meta:
        ordering = ["-updated_at"]


# ==========================================
# SUBSCRIPTION PAYMENT RECORDS
# ==========================================

class SubscriptionPayment(models.Model):

    PAYMENT_STATUS_CHOICES = [
        ("pending", "Pending"),
        ("successful", "Successful"),
        ("failed", "Failed"),
        ("refunded", "Refunded"),
    ]

    PLAN_CHOICES = [
        ("standard", "Standard"),
        ("premium", "Premium"),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="subscription_payments"
    )

    plan = models.CharField(
        max_length=20,
        choices=PLAN_CHOICES
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )

    currency = models.CharField(
        max_length=10,
        default="USD"
    )

    payment_provider = models.CharField(
        max_length=30,
        default="paystack"
    )

    transaction_reference = models.CharField(
        max_length=150,
        unique=True
    )

    paystack_transaction_id = models.CharField(
        max_length=100,
        blank=True,
        default=""
    )

    paystack_subscription_code = models.CharField(
        max_length=150,
        blank=True,
        default=""
    )

    description = models.CharField(
        max_length=255,
        blank=True,
        default=""
    )

    # BILLING PERIOD

    billing_period_start = models.DateTimeField(
        null=True,
        blank=True
    )

    billing_period_end = models.DateTimeField(
        null=True,
        blank=True
    )

    status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS_CHOICES,
        default="pending"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.email} - {self.plan} - {self.status}"


# ==========================================
# PAYSTACK WEBHOOK EVENT TRACKING
# ==========================================

class PaystackWebhookEvent(models.Model):

    event_key = models.CharField(
        max_length=255,
        unique=True
    )

    event_type = models.CharField(
        max_length=100
    )

    processed = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    processed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    def __str__(self):
        return f"{self.event_type} - {self.event_key}"
        
# ==========================================
# AI USAGE ANALYTICS
# ==========================================

from .usage_models import AIUsageRecord

# COMPANION GOAL TRACKING
from .goal_models import CompanionGoal, GoalProgress

from .goal_preferences import GoalPreferences
