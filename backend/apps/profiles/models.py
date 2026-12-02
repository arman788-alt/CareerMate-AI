from pathlib import Path
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models


def normalize_name(value):
    return " ".join(value.split())


class University(models.Model):
    name = models.CharField(max_length=180, unique=True)

    def save(self, *args, **kwargs):
        self.name = normalize_name(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Department(models.Model):
    university = models.ForeignKey(
        University,
        on_delete=models.CASCADE,
        related_name="departments",
    )
    name = models.CharField(max_length=160)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("university", "name"),
                name="unique_department_per_university",
            )
        ]
        ordering = ("name",)

    def save(self, *args, **kwargs):
        self.name = normalize_name(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} — {self.university.name}"


class Skill(models.Model):
    name = models.CharField(max_length=80, unique=True)

    class Meta:
        ordering = ("name",)

    def save(self, *args, **kwargs):
        self.name = normalize_name(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class CareerInterest(models.Model):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ("name",)

    def save(self, *args, **kwargs):
        self.name = normalize_name(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class StudentProfile(models.Model):
    user = models.OneToOneField(
        "accounts.User",
        on_delete=models.CASCADE,
        related_name="student_profile",
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        related_name="student_profiles",
    )
    phone_number = models.CharField(
        max_length=30,
        blank=True,
        validators=(
            RegexValidator(
                regex=r"^\+?[0-9\s().-]{7,30}$",
                message="Enter a valid phone number.",
            ),
        ),
    )
    location = models.CharField(max_length=120, blank=True)
    headline = models.CharField(max_length=160, blank=True)
    summary = models.TextField(max_length=2000, blank=True)
    cgpa = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        null=True,
        blank=True,
        validators=(MinValueValidator(0), MaxValueValidator(10)),
    )
    graduation_year = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=(MinValueValidator(1900), MaxValueValidator(2100)),
    )
    portfolio_url = models.URLField(max_length=300, blank=True)
    skills = models.ManyToManyField(
        Skill,
        through="ProfileSkill",
        related_name="student_profiles",
        blank=True,
    )
    career_interests = models.ManyToManyField(
        CareerInterest,
        related_name="student_profiles",
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-updated_at",)

    def __str__(self):
        return f"Profile for {self.user.email}"


class ProfileSkill(models.Model):
    class Proficiency(models.TextChoices):
        BEGINNER = "beginner", "Beginner"
        INTERMEDIATE = "intermediate", "Intermediate"
        ADVANCED = "advanced", "Advanced"
        EXPERT = "expert", "Expert"

    profile = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="profile_skills",
    )
    skill = models.ForeignKey(
        Skill,
        on_delete=models.PROTECT,
        related_name="profile_skills",
    )
    proficiency = models.CharField(max_length=20, choices=Proficiency.choices)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("profile", "skill"),
                name="unique_skill_per_student_profile",
            )
        ]
        ordering = ("skill__name",)

    def __str__(self):
        return f"{self.skill.name} ({self.proficiency})"


class Education(models.Model):
    profile = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="education_history",
    )
    university = models.ForeignKey(
        University,
        on_delete=models.PROTECT,
        related_name="education_history",
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        related_name="education_history",
        null=True,
        blank=True,
    )
    qualification = models.CharField(max_length=120)
    field_of_study = models.CharField(max_length=120)
    start_year = models.PositiveSmallIntegerField(
        validators=(MinValueValidator(1900), MaxValueValidator(2100))
    )
    graduation_year = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=(MinValueValidator(1900), MaxValueValidator(2100)),
    )
    cgpa = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        null=True,
        blank=True,
        validators=(MinValueValidator(0), MaxValueValidator(10)),
    )
    is_current = models.BooleanField(default=False)
    description = models.TextField(max_length=1200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-start_year", "qualification")

    def clean(self):
        if self.department_id and self.department.university_id != self.university_id:
            raise ValidationError(
                {"department": "The department must belong to the selected university."}
            )
        if self.graduation_year and self.graduation_year < self.start_year:
            raise ValidationError(
                {"graduation_year": "Graduation year cannot be before the start year."}
            )

    def __str__(self):
        return f"{self.qualification} — {self.university.name}"


class WorkExperience(models.Model):
    profile = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="work_experiences",
    )
    company_name = models.CharField(max_length=160)
    job_title = models.CharField(max_length=160)
    description = models.TextField(max_length=2000, blank=True)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    is_current = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-start_date", "company_name")

    def clean(self):
        if self.is_current and self.end_date:
            raise ValidationError(
                {"end_date": "Current work experience cannot have an end date."}
            )
        if self.end_date and self.end_date < self.start_date:
            raise ValidationError(
                {"end_date": "End date cannot be before start date."}
            )

    def __str__(self):
        return f"{self.job_title} at {self.company_name}"


class Project(models.Model):
    profile = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="projects",
    )
    title = models.CharField(max_length=160)
    description = models.TextField(max_length=2000, blank=True)
    project_url = models.URLField(max_length=300, blank=True)
    repository_url = models.URLField(max_length=300, blank=True)
    skills = models.ManyToManyField(Skill, related_name="projects", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("title",)

    def __str__(self):
        return self.title


def validate_pdf_file(uploaded_file):
    maximum_size = 5 * 1024 * 1024
    if uploaded_file.size > maximum_size:
        raise ValidationError("PDF files must be 5 MB or smaller.")
    if Path(uploaded_file.name).suffix.lower() != ".pdf":
        raise ValidationError("Only PDF files are allowed.")

    original_position = uploaded_file.tell()
    uploaded_file.seek(0)
    signature = uploaded_file.read(5)
    uploaded_file.seek(original_position)
    if signature != b"%PDF-":
        raise ValidationError("The uploaded file does not contain a valid PDF header.")


def resume_upload_path(instance, filename):
    return f"resumes/user_{instance.profile.user_id}/{uuid4().hex}.pdf"


class Resume(models.Model):
    profile = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="resumes",
    )
    file = models.FileField(upload_to=resume_upload_path, validators=(validate_pdf_file,))
    original_filename = models.CharField(max_length=255)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-uploaded_at",)

    def delete(self, *args, **kwargs):
        self.file.delete(save=False)
        return super().delete(*args, **kwargs)

    def __str__(self):
        return self.original_filename
