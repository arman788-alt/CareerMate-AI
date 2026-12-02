from apps.administration.models import AuditEvent
from apps.jobs.models import Job


def record_user_update(actor, user, previous_values, new_values):
    """Record only changed role/status values; never copy account contact data."""
    changes = {
        field: {"from": previous_values[field], "to": new_values[field]}
        for field in new_values
        if previous_values[field] != new_values[field]
    }
    if not changes:
        return None
    return AuditEvent.objects.create(
        actor=actor,
        action="user_updated",
        entity_type="user",
        entity_id=str(user.pk),
        metadata={"changes": changes},
    )


def record_company_status_update(actor, company, previous_status, new_status):
    """Record only the moderation state transition, without company content."""
    if previous_status == new_status:
        return None
    return AuditEvent.objects.create(
        actor=actor,
        action="company_status_updated",
        entity_type="company",
        entity_id=str(company.pk),
        metadata={"is_active": {"from": previous_status, "to": new_status}},
    )


def record_job_status_update(actor, job: Job, previous_status: str, new_status: str):
    """Record a job moderation transition without storing job description text."""
    if previous_status == new_status:
        return None
    return AuditEvent.objects.create(
        actor=actor,
        action="job_status_updated",
        entity_type="job",
        entity_id=str(job.pk),
        metadata={"status": {"from": previous_status, "to": new_status}},
    )
