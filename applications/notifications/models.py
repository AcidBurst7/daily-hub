from django.conf import settings
from django.db import models


class NotificationType(models.Model):
    code = models.CharField(
        max_length=100,
        unique=True,
    )
    name = models.CharField(
        max_length=255,
    )
    description = models.TextField(
        blank=True,
    )
    is_active = models.BooleanField(
        default=True,
    )

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "Тип оповещения"
        verbose_name_plural = "Типы оповещений"


class UserNotificationSetting(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notification_settings",
    )
    notification_type = models.ForeignKey(
        NotificationType,
        on_delete=models.CASCADE,
        related_name="user_settings",
    )
    email_enabled = models.BooleanField(
        default=True,
    )

    class Meta:
        verbose_name = "Тип оповещения пользователя"
        verbose_name_plural = "Оповещения пользователей"

        constraints = [
            models.UniqueConstraint(
                fields=["user", "notification_type"],
                name="unique_user_notification_type",
            )
        ]

    def __str__(self):
        return (
            f"{self.user} — "
            f"{self.notification_type} — "
            f"email: {self.email_enabled}"
        )
