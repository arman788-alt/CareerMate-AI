from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import F, Q

from apps.companies.models import Company
from apps.profiles.models import Skill


class Job(models.Model):
    class EmploymentType(models.TextChoices):
        FULL_TIME = "full_time", "Full-time"
        PART_TIME = "part_time", "Part-time"
        CONTRACT = "contract", "Contract"
        INTERNSHIP = "internship", "Internship"

    class WorkMode(models.TextChoices):
        ONSITE = "onsite", "On-site"
        HYBRID = "hybrid", "Hybrid"
        REMOTE = "remote", "Remote"

    class ExperienceLevel(models.TextChoices):
        ENTRY_LEVEL = "entry_level", "Entry-level"
        JUNIOR = "junior", "Junior"
        MID_LEVEL = "mid_level", "Mid-level"
        SENIOR = "senior", "Senior"
        EXECUTIVE = "executive", "Executive"

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"
        CLOSED = "closed", "Closed"
        ARCHIVED = "archived", "Archived"

    company = models.ForeignKey(
        Company,
        on_delete=models.PROTECT,
        related_name="jobs",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_jobs",
    )
    title = models.CharField(max_length=180)
    description = models.TextField(max_length=8000)
    education_requirements = models.TextField(max_length=2000, blank=True)
    experience_requirements = models.TextField(max_length=2000, blank=True)
    minimum_experience_years = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=(MinValueValidator(0), MaxValueValidator(60)),
    )
    employment_type = models.CharField(max_length=20, choices=EmploymentType.choices)
    experience_level = models.CharField(
        max_length=16,
        choices=ExperienceLevel.choices,
        default=ExperienceLevel.ENTRY_LEVEL,
    )
    work_mode = models.CharField(
        max_length=12,
        choices=WorkMode.choices,
        default=WorkMode.ONSITE,
    )
    location = models.CharField(max_length=160, blank=True)
    salary_min = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        validators=(MinValueValidator(0),),
    )
    salary_max = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        validators=(MinValueValidator(0),),
    )
    salary_currency = models.CharField(max_length=3, default="BDT")
    application_deadline = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=12,
        choices=Status.choices,
        default=Status.DRAFT,
    )
    skills = models.ManyToManyField(
        Skill,
        through="JobSkill",
        related_name="jobs",
        blank=True,
    )
    published_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(salary_min__isnull=True)
                    | Q(salary_max__isnull=True)
                    | Q(salary_min__lte=F("salary_max"))
                ),
                name="job_salary_min_not_above_max",
            )
        ]
        indexes = [
            models.Index(fields=("status", "application_deadline")),
            models.Index(fields=("company", "status")),
            models.Index(fields=("employment_type", "work_mode")),
            models.Index(fields=("location",)),
        ]

    def clean(self):
        if (
            self.salary_min is not None
            and self.salary_max is not None
            and self.salary_min > self.salary_max
        ):
            raise ValidationError({"salary_max": "Salary maximum must be at least the minimum."})

    def __str__(self):
        return f"{self.title} — {self.company.name}"


class JobSkill(models.Model):
    class RequirementType(models.TextChoices):
        REQUIRED = "required", "Required"
        PREFERRED = "preferred", "Preferred"

    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="job_skills")
    skill = models.ForeignKey(Skill, on_delete=models.PROTECT, related_name="job_skills")
    requirement_type = models.CharField(max_length=12, choices=RequirementType.choices)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("job", "skill"),
                name="unique_skill_per_job",
            )
        ]
        ordering = ("requirement_type", "skill__name")

    def __str__(self):
        return f"{self.skill.name} ({self.requirement_type})"
