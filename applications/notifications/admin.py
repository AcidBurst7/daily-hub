from django.contrib import admin
from .models import NotificationType, UserNotificationSetting


@admin.register(NotificationType)
class NotificationTypeAdmin(admin.ModelAdmin):
    list_display = ['code', 'name', 'description', 'is_active']

@admin.register(UserNotificationSetting)
class UserNotificationSettingAdmin(admin.ModelAdmin):
    list_display = ['user', 'notification_type', 'email_enabled']