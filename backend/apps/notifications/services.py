"""Create privacy-safe in-app notifications for application events."""

from apps.companies.models import CompanyMembership
from apps.notifications.models import Notification

RECRUITER_ROLES = (
    CompanyMembership.Role.OWNER,
    CompanyMembership.Role.RECRUITER,
)


def _create_notification(recipient, actor, application, notification_type, message):
    """Skip self-notifications and keep the stored message within its limit."""

    if recipient == actor:
        return None
    return Notification.objects.create(
        recipient=recipient,
        actor=actor,
        application=application,
        notification_type=notification_type,
        message=message[:500],
    )


def _company_recipients(company, actor):
    """Return active owners and recruiters who can review company applications."""

    memberships = (
        CompanyMembership.objects.filter(
            company=company,
            role__in=RECRUITER_ROLES,
            is_active=True,
            user__is_active=True,
        )
        .exclude(user=actor)
        .select_related("user")
    )
    return [membership.user for membership in memberships]


def notify_application_submitted(application, actor):
    """Tell the company's active hiring team about a new application."""

    message = (
        f"New application for {application.job.title} "
        f"from {application.candidate.user.full_name}."
    )
    return [
        _create_notification(
            recipient=recipient,
            actor=actor,
            application=application,
            notification_type=Notification.Type.APPLICATION_SUBMITTED,
            message=message,
        )
        for recipient in _company_recipients(application.job.company, actor)
    ]


def notify_application_status_changed(application, actor):
    """Notify the candidate, or the company when the candidate withdraws.

    Recruiters receive a notification only when the candidate changes the
    status (currently a withdrawal). The candidate receives one when a
    recruiter changes it. This keeps both sides informed without email.
    """

    status_label = application.get_status_display()
    if actor == application.candidate.user:
        message = (
            f"{application.candidate.user.full_name} moved their application "
            f"for {application.job.title} to {status_label.lower()}."
        )
        return [
            _create_notification(
                recipient=recipient,
                actor=actor,
                application=application,
                notification_type=Notification.Type.APPLICATION_STATUS_CHANGED,
                message=message,
            )
            for recipient in _company_recipients(application.job.company, actor)
        ]

    message = (
        f"Your application for {application.job.title} "
        f"moved to {status_label.lower()}."
    )
    return [
        _create_notification(
            recipient=application.candidate.user,
            actor=actor,
            application=application,
            notification_type=Notification.Type.APPLICATION_STATUS_CHANGED,
            message=message,
        )
    ]
