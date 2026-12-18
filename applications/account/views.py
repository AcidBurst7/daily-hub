import os
from datetime import timedelta
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.utils import timezone
from django.shortcuts import render, redirect


from .forms import (
    UserRegistrationForm, 
    UserEditForm, 
    ProfileEditForm,
    UserNotificationSettingsEditForm
)
from .models import Profile
from applications.tasks.models import Board, Column, Task

@login_required
def dashboard(request):
    user = request.user
    user_profile = Profile.objects.filter(user_id=request.user.id).first()

    now = timezone.now()
    today = now.date()
    yesterday = today - timedelta(days=1)

    stats = {
        "boards": Board.objects.filter(user=user).count(),

        "columns": Column.objects.filter(
            board__user=user
        ).count(),

        "tasks": Task.objects.filter(
            column__board__user=user,
            is_archived=False
        ).count(),

        "completed_tasks": Task.objects.filter(
            column__board__user=user,
            completed_at__isnull=False
        ).count(),

        "active_tasks": Task.objects.filter(
            column__board__user=user,
            completed_at__isnull=True
        ).count(),

        "today_tasks": Task.objects.filter(
            column__board__user=user,
            created_at__date=today
        ).count(),

        "without_deadlines": Task.objects.filter(
            column__board__user=user,
            deadline__isnull=True,
            completed_at__isnull=True
        ).count(),
    }

    completed = stats["completed_tasks"]
    total = stats["tasks"]

    stats["completion_percent"] = (
        round(completed / total * 100)
        if total else 0
    )
    
    return render(
        request,
        'account/dashboard.html',
        {
            'section': 'dashboard',
            'user_profile': user_profile,
            'user_stats': stats
        }
    )

def register(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            Profile.objects.create(user=user)
            return render(
                request,
                'registration/register_done.html',
                {'form': user}
            )
    else:
        form = UserRegistrationForm()
    return render(
        request,
        'registration/register.html',
        {'form': form}
    )

@login_required
@transaction.atomic
def profile_edit(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        user_form = UserEditForm(
            instance=request.user,
            data=request.POST
        )
        profile_form = ProfileEditForm(
            instance=profile,
            data=request.POST,
            files=request.FILES
        )
        notification_form = UserNotificationSettingsEditForm(
            request.POST,
            user=request.user,
        )

        old_photo_path = None

        if "photo" in request.FILES and profile.photo:
            old_photo_path = profile.photo.path

        if (
            user_form.is_valid() and 
            profile_form.is_valid() and 
            notification_form.is_valid()
        ):
            user_form.save()
            profile_form.save()
            notification_form.save()

            if old_photo_path and os.path.exists(old_photo_path):
                try:
                    os.remove(old_photo_path)
                except OSError:
                    pass
            messages.success(
                request,
                "Профиль и настройки оповещений сохранены."
            )
            return redirect("account:profile_edit")
    else:
        user_form = UserEditForm(instance=request.user)
        profile_form = ProfileEditForm(instance=profile)
        notification_form = UserNotificationSettingsEditForm(
            user=request.user
        )
    return render(request, 'account/profile.html',
        {
            'user_form': user_form,
            'profile_form': profile_form,
            'notification_form': notification_form
        }
    )