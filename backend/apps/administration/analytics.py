from datetime import timedelta

from django.db.models import Count, Q
from django.db.models.functions import TruncDate
from django.utils import timezone

from apps.accounts.models import User
from apps.administration.models import AuditEvent
from apps.applications.models import JobApplication
from apps.companies.models import Company
from apps.jobs.models import Job


def _status_counts(queryset, status_choices):
    counts = queryset.values("status").annotate(total=Count("pk"))
    result = {status: 0 for status, _label in status_choices}
    result.update({row["status"]: row["total"] for row in counts})
    return result


def get_admin_analytics_summary():
    """Return platform totals and a seven-day trend without personal data."""
    today = timezone.localdate()
    first_day = today - timedelta(days=6)
    user_totals = User.objects.aggregate(
        total=Count("pk"),
        active=Count("pk", filter=Q(is_active=True)),
        students=Count("pk", filter=Q(role=User.Role.STUDENT)),
        recruiters=Count("pk", filter=Q(role=User.Role.RECRUITER)),
        administrators=Count("pk", filter=Q(role=User.Role.ADMINISTRATOR)),
    )
    company_totals = Company.objects.aggregate(
        total=Count("pk"),
        active=Count("pk", filter=Q(is_active=True)),
    )
    job_statuses = _status_counts(Job.objects.all(), Job.Status.choices)
    application_statuses = _status_counts(
        JobApplication.objects.all(), JobApplication.Status.choices
    )

    application_rows = (
        JobApplication.objects.filter(submitted_at__date__gte=first_day)
        .annotate(day=TruncDate("submitted_at"))
        .values("day")
        .annotate(total=Count("pk"))
    )
    job_rows = (
        Job.objects.filter(created_at__date__gte=first_day)
        .annotate(day=TruncDate("created_at"))
        .values("day")
        .annotate(total=Count("pk"))
    )
    application_by_day = {row["day"]: row["total"] for row in application_rows}
    jobs_by_day = {row["day"]: row["total"] for row in job_rows}
    daily_activity = []
    for offset in range(7):
        day = first_day + timedelta(days=offset)
        daily_activity.append({
            "date": day.isoformat(),
            "applications": application_by_day.get(day, 0),
            "jobs": jobs_by_day.get(day, 0),
        })

    return {
        "generated_at": timezone.now(),
        "users": user_totals,
        "companies": {
            **company_totals,
            "inactive": company_totals["total"] - company_totals["active"],
        },
        "jobs": {
            "total": sum(job_statuses.values()),
            "published": job_statuses[Job.Status.PUBLISHED],
            "by_status": job_statuses,
        },
        "applications": {
            "total": sum(application_statuses.values()),
            "by_status": application_statuses,
        },
        "recent_activity": {
            "audit_events": AuditEvent.objects.filter(created_at__date__gte=first_day).count(),
            "daily": daily_activity,
        },
    }
