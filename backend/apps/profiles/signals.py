import logging

from django.db import transaction
from django.db.models.signals import post_delete
from django.dispatch import receiver

from apps.profiles.models import Resume

logger = logging.getLogger(__name__)


def _delete_stored_file(storage, name):
    try:
        storage.delete(name)
    except Exception:
        # Never log the private storage path; the database record is already gone.
        logger.warning("Resume file cleanup failed.")


@receiver(post_delete, sender=Resume)
def delete_resume_file(sender, instance, **kwargs):
    """Remove stored bytes for direct, queryset, and cascaded resume deletes."""

    name = instance.file.name
    if not name:
        return
    storage = instance.file.storage
    transaction.on_commit(lambda: _delete_stored_file(storage, name))
