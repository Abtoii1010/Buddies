from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.validators import MinValueValidator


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

    # ==========================================
    # PERSONAL INFORMATION
    # ==========================================

    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=20, blank=True)

    # ==========================================
    # COMPANION SETTINGS
    # ==========================================

    # All companions selected by the user
    selected_companions = models.JSONField(
        default=list,
        blank=True
    )

    # Currently active companion
    active_companion = models.CharField(
        max_length=100,
        blank=True,
        default=""
    )

    # Individual settings for each companion
    companion_settings = models.JSONField(
        default=dict,
        blank=True
    )

    # ==========================================
    # COMPANION REPLACEMENT TRACKING
    # ==========================================

    # Number of companion replacements used this month
    companion_replacements_used = models.PositiveIntegerField(
        default=0
    )

    # Month in which the replacement allowance applies
    companion_replacement_month = models.DateField(
        null=True,
        blank=True
    )

    # ==========================================
    # LEGACY COMPANION SETTINGS
    # Preserved for compatibility
    # ==========================================

    companion_name = models.CharField(
        max_length=100,
        blank=True
    )

    companion_personality = models.JSONField(
        default=list,
        blank=True
    )

    communication_style = models.CharField(
        max_length=100,
        blank=True
    )

    custom_instructions = models.TextField(
        blank=True
    )

    # ==========================================
    # SUBSCRIPTION
    # ==========================================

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

    # ==========================================
    # PAYSTACK REFERENCES
    # ==========================================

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

    # ==========================================
    # DAILY MESSAGE USAGE
    # ==========================================

    messages_used = models.PositiveIntegerField(
        default=0
    )

    usage_date = models.DateField(
        default=timezone.localdate
    )

    # ==========================================
    # MONTHLY VOICE USAGE
    # ==========================================

    voice_minutes_used = models.PositiveIntegerField(
        default=0
    )

    voice_usage_month = models.DateField(
        default=timezone.localdate
    )

    # ==========================================
    # ACCOUNT CREATION
    # ==========================================

    created_at = models.DateTimeField(
        auto_now_add=True
    )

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

    title = models.CharField(
        max_length=200,
        default="New Conversation"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.email} - {self.title}"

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

    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name="messages"
    )

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES
    )

    content = models.TextField()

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

    paystack_subscription_code = models.CharField(
        max_length=150,
        blank=True,
        default=""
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