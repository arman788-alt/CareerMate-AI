from django.conf import settings
from django.db import models


class Company(models.Model):
    name = models.CharField(max_length=180)
    description = models.TextField(max_length=3000, blank=True)
    website = models.URLField(max_length=300, blank=True)
    location = models.CharField(max_length=160, blank=True)
    is_active = models.BooleanField(default=True)
    recruiters = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        through="CompanyMembership",
        related_name="companies",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("name",)

    def save(self, *args, **kwargs):
        self.name = " ".join(self.name.split())
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class CompanyMembership(models.Model):
    class Role(models.TextChoices):
        OWNER = "owner", "Owner"
        RECRUITER = "recruiter", "Recruiter"
        VIEWER = "viewer", "Viewer"

    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name="memberships",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="company_memberships",
    )
    role = models.CharField(max_length=20, choices=Role.choices)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("company", "user"),
                name="unique_company_membership",
            )
        ]
        indexes = [models.Index(fields=("user", "is_active"))]
        ordering = ("company__name", "user__email")

    def __str__(self):
        return f"{self.user.email} — {self.company.name} ({self.role})"
