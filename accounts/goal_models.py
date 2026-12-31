from django.conf import settings
from django.db import models


class CompanionGoal(models.Model):

    STATUS_CHOICES = [
        ("active", "Active"),
        ("paused", "Paused"),
        ("completed", "Completed"),
        ("abandoned", "Abandoned"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="companion_goals",
    )

    title = models.CharField(max_length=200)

    normalized_title = models.CharField(max_length=250)

    description = models.TextField(blank=True, default="")

    companion_type = models.CharField(
        max_length=100,
        blank=True,
        default="",
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="active",
    )

    completed_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

        constraints = [
            models.UniqueConstraint(
                fields=["user", "normalized_title"],
                name="unique_user_goal_title",
            ),
        ]

        indexes = [
            models.Index(fields=["user", "status"]),
        ]

    def __str__(self):
        return self.title


class GoalProgress(models.Model):

    goal = models.ForeignKey(
        CompanionGoal,
        on_delete=models.CASCADE,
        related_name="progress_updates",
    )

    content = models.CharField(max_length=500)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return self.content[:80]
