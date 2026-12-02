from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import UserCreationForm

from apps.accounts.models import User


class CareerMateUserCreationForm(UserCreationForm):
    """Use email and the CareerMate profile fields in the admin add form."""

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("email", "full_name", "role")


@admin.register(User)
class CareerMateUserAdmin(UserAdmin):
    add_form = CareerMateUserCreationForm
    ordering = ("email",)
    list_display = ("email", "full_name", "role", "is_active", "email_verified", "is_staff")
    list_filter = ("role", "is_active", "email_verified", "is_staff")
    search_fields = ("email", "full_name")
    readonly_fields = ("last_login", "email_verified_at", "created_at", "updated_at")
    filter_horizontal = ("groups", "user_permissions")
    fieldsets = (
        ("Account", {"fields": ("email", "full_name", "role")}),
        ("Access", {"fields": ("is_active", "email_verified", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Dates", {"fields": ("last_login", "email_verified_at", "created_at", "updated_at")}),
    )
    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("email", "full_name", "role", "password1", "password2", "is_staff", "is_superuser"),
        }),
    )
