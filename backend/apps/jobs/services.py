from django.db.models import Q
from django.utils import timezone

from apps.jobs.models import Job


def get_public_jobs():
    """Return published jobs that are still accepting applications."""

    return (
        Job.objects.filter(
            status=Job.Status.PUBLISHED,
            company__is_active=True,
        )
        .filter(
            Q(application_deadline__isnull=True)
            | Q(application_deadline__gte=timezone.localdate())
        )
        .select_related("company")
        .prefetch_related("job_skills__skill")
        .distinct()
    )
