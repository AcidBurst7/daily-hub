from django import forms
from django.contrib.auth.forms import (
    AuthenticationForm, 
    PasswordChangeForm,
    PasswordResetForm,
    SetPasswordForm,
    UserCreationForm
)
from django.contrib.auth.models import User
from django.utils.safestring import mark_safe
from .models import Profile
from applications.notifications.models import NotificationType, UserNotificationSetting


class UserEditForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['username', 'email']
        help_texts = {
            'username': 'Ваш никнейм',
            'email': 'Ваш e-mail',
        }
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({
                'class': 'form-control'
            })

class ProfileEditForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ['photo']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({
                'class': 'form-control'
            })

class UserNotificationSettingsEditForm(forms.Form):
    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

        types = list(NotificationType.objects.filter(is_active=True).order_by("id"))
        existing = dict(
            UserNotificationSetting.objects.filter(
                user=user,
                notification_type__in=types,
            ).values_list("notification_type_id", "email_enabled")
        )

        self.rows = []

        for n_type in types:
            field_name = f"notif_{n_type.pk}"
            self.fields[field_name] = forms.BooleanField(
                label=n_type.name,
                help_text=n_type.description,
                required=False,
                initial=existing.get(n_type.pk, False),
                widget=forms.CheckboxInput(
                    attrs={
                        "class": "form-check-input",
                        "role": "switch"
                    }
                )
            )
            self.rows.append((n_type, self[field_name]))

    def save(self):
        types = NotificationType.objects.filter(is_active=True)
        existing_map = {
            s.notification_type_id: s
            for s in UserNotificationSetting.objects.filter(
                user=self.user,
                notification_type__in=types,
            )
        }
        to_create = []
        to_update = []
        for n_type in types:
            enabled = self.cleaned_data[f"notif_{n_type.pk}"]
            obj = existing_map.get(n_type.pk)
            if obj is None:
                to_create.append(
                    UserNotificationSetting(
                        user=self.user,
                        notification_type=n_type,
                        email_enabled=enabled,
                    )
                )
            elif obj.email_enabled != enabled:
                obj.email_enabled = enabled
                to_update.append(obj)

        if to_create:
            UserNotificationSetting.objects.bulk_create(to_create)
        if to_update:
            UserNotificationSetting.objects.bulk_update(
                to_update, ["email_enabled"]
            )


class UserRegistrationForm(UserCreationForm):
    email = forms.EmailField(
        required=True, 
        label="Email",
        widget=forms.EmailInput(attrs={'class': 'form-control'}),
    )
    first_name = forms.CharField(
        required=True, 
        label="Имя",
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    username = forms.CharField(
        required=True, 
        label="Логин",
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    password1 = forms.CharField(
        label="Пароль",
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
    )
    password2 = forms.CharField(
        label="Повторите пароль",
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
    )
    agree_to_terms = forms.BooleanField(
        required=True,  # Делает поле обязательным для заполнения
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        label=mark_safe(
            'Регистрируясь, я принимаю условия <a href="/terms/" target="_blank">Пользовательского соглашения</a> '
            'и даю согласие на обработку моих персональных данных в соответствии с '
            '<a href="/privacy/" target="_blank">Политикой конфиденциальности</a>.'
        )
    )

    class Meta:
        model = User
        fields = (
            "username",
            "first_name",
            "email",
        )
    

class LoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"
            # "form-label"


class CustomPasswordChangeForm(PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        placeholders = {
            "old_password": "Текущий пароль",
            "new_password1": "Новый пароль",
            "new_password2": "Подтверждение нового пароля",
        }

        for name, field in self.fields.items():
            field.widget.attrs.update({
                "class": "form-control",
                "placeholder": placeholders[name]
            })


class CustomPasswordResetForm(PasswordResetForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"


class CustomPSetPasswordForm(SetPasswordForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"
