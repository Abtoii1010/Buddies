from django.conf import settings
from django.db import models


class GoalPreferences(models.Model):

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="goal_preferences",
    )

    automatic_tracking = models.BooleanField(
        default=False,
    )

    contextual_followups = models.BooleanField(
        default=False,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        verbose_name = "Goal preferences"
        verbose_name_plural = "Goal preferences"

    def __str__(self):
        return f"Goal preferences for user {self.user_id}"


def get_goal_preferences(user):

    preferences, _ = GoalPreferences.objects.get_or_create(
        user=user,
    )

    return preferences


def is_goal_tracking_enabled(user):

    return get_goal_preferences(
        user
    ).automatic_tracking


def are_goal_followups_enabled(user):

    return get_goal_preferences(
        user
    ).contextual_followups
