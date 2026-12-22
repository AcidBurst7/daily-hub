import time
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.html import strip_tags
from celery import shared_task

from applications.notifications.models import (
    NotificationType,
    UserNotificationSetting
)
from applications.tasks.models import Task, Board

User = get_user_model()


@shared_task
def update_last_seen():
    print(f"Beat works! {timezone.now()}")


@shared_task
def dispatch_morning_digests():
    notif_type = NotificationType.objects.filter(
        code="daily_digest",
        is_active=True,
    ).first()
    if not notif_type:
        return

    user_ids = (
        UserNotificationSetting.objects.filter(
            notification_type=notif_type,
            email_enabled=True,
            user__is_active=True,
        ).values_list("user_id", flat=True)
    )

    for user_id in user_ids:
        send_user_morning_digest.delay(user_id)

@shared_task(
    autoretry_for=(Exception,), 
    retry_backoff=60, 
    retry_kwargs={"max_retries": 3}
)
def send_user_morning_digest(user_id: int):
    user = User.objects.filter(pk=user_id, is_active=True).first()
    if not user or not user.email:
        return

    notif_type = NotificationType.objects.filter(
        code="daily_digest",
        is_active=True,
    ).first()
    if not notif_type:
        return

    setting = UserNotificationSetting.objects.filter(
        user=user,
        notification_type=notif_type
    ).first()
    if not setting or not setting.email_enabled:
        return

    # Подставь свои модели/поля для незакрытых задач и списков задач:
    open_tasks = (
        Task.objects.filter(
            column__board__user_id=user_id,
            completed_at__isnull=True,
            is_archived=False,
        )
        .select_related("column", "column__board")
        .order_by("deadline", "order")
    )

    task_lists = (
        Board.objects.filter(user_id=user_id)
        .prefetch_related("columns")
        .order_by("id")
    )

    if not open_tasks or not task_lists:
        return

    context = {
        "user": user,
        "open_tasks": open_tasks,
        "task_lists": task_lists,
    }
    subject = f"☀️ Твои задачи на сегодня ({len(open_tasks)}) — Daily Hub"
    html_body = render_to_string("emails/morning_digest.html", context)

    send_mail(
        subject=subject,
        message=strip_tags(html_body),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
        html_message=html_body,
    )