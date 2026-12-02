from django.db import migrations
from django.utils import timezone


def mark_existing_users_verified(apps, schema_editor):
    """Accounts created before verification existed are treated as verified."""
    User = apps.get_model("accounts", "User")
    User.objects.filter(email_verified=False).update(
        email_verified=True,
        email_verified_at=timezone.now(),
    )


def noop(apps, schema_editor):
    """Reversing this data migration cannot recover the original policy."""
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0002_user_email_verification"),
    ]

    operations = [
        migrations.RunPython(mark_existing_users_verified, noop),
    ]
