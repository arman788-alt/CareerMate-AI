from django.conf import settings
from django.db import models

from apps.jobs.models import Job
from apps.profiles.models import Resume, StudentProfile


class JobApplication(models.Model):
    class Status(models.TextChoices):
        SUBMITTED = "submitted", "Submitted"
        UNDER_REVIEW = "under_review", "Under review"
        SHORTLISTED = "shortlisted", "Shortlisted"
        REJECTED = "rejected", "Rejected"
        WITHDRAWN = "withdrawn", "Withdrawn"
        HIRED = "hired", "Hired"

    job = models.ForeignKey(Job, on_delete=models.PROTECT, related_name="applications")
    candidate = models.ForeignKey(
        StudentProfile,
        on_delete=models.PROTECT,
        related_name="applications",
    )
    resume = models.ForeignKey(
        Resume,
        on_delete=models.SET_NULL,
        related_name="applications",
        null=True,
        blank=True,
    )
    cover_letter = models.TextField(max_length=3000, blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.SUBMITTED,
    )
    submitted_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-submitted_at",)
        constraints = [
            models.UniqueConstraint(
                fields=("job", "candidate"),
                name="unique_candidate_application_per_job",
            )
        ]
        indexes = [
            models.Index(fields=("candidate", "submitted_at")),
            models.Index(fields=("job", "status")),
        ]

    def __str__(self):
        return f"{self.candidate.user.email} — {self.job.title} ({self.status})"


class ApplicationStatusHistory(models.Model):
    application = models.ForeignKey(
        JobApplication,
        on_delete=models.CASCADE,
        related_name="status_history",
    )
    from_status = models.CharField(max_length=20, blank=True)
    to_status = models.CharField(max_length=20, choices=JobApplication.Status.choices)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="application_status_changes",
    )
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("changed_at", "id")

    def __str__(self):
        return f"{self.application_id}: {self.from_status} → {self.to_status}"
