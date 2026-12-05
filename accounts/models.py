from django.db import models
from django.contrib.auth.models import User


# ==========================================
# USER PROFILE
# ==========================================

class Profile(models.Model):

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="profile"
    )

    date_of_birth = models.DateField(null=True, blank=True)

    gender = models.CharField(max_length=20, blank=True)

    selected_companions = models.JSONField(default=list, blank=True)

    companion_name = models.CharField(max_length=100, blank=True)

    companion_personality = models.JSONField(default=list, blank=True)

    communication_style = models.CharField(max_length=100, blank=True)

    custom_instructions = models.TextField(blank=True)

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
# CHAT MESSAGES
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