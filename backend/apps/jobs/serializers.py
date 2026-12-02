from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from apps.companies.models import Company
from apps.profiles.models import normalize_name
from apps.profiles.services import get_or_create_skill
from apps.jobs.models import Job, JobSkill


class JobCompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = ("id", "name", "website", "location")
        read_only_fields = fields


class JobSerializer(serializers.ModelSerializer):
    company = JobCompanySerializer(read_only=True)
    required_skills = serializers.ListField(
        child=serializers.CharField(max_length=80),
        write_only=True,
        required=False,
        max_length=50,
    )
    preferred_skills = serializers.ListField(
        child=serializers.CharField(max_length=80),
        write_only=True,
        required=False,
        max_length=50,
    )
    salary_currency = serializers.RegexField(
        regex=r"^[A-Za-z]{3}$",
        max_length=3,
        required=False,
    )

    class Meta:
        model = Job
        fields = (
            "id",
            "company",
            "title",
            "description",
            "required_skills",
            "preferred_skills",
            "education_requirements",
            "experience_requirements",
            "minimum_experience_years",
            "employment_type",
            "experience_level",
            "work_mode",
            "location",
            "salary_min",
            "salary_max",
            "salary_currency",
            "application_deadline",
            "status",
            "published_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "company",
            "status",
            "published_at",
            "created_at",
            "updated_at",
        )

    def validate_salary_currency(self, value):
        return value.upper()

    def validate_required_skills(self, values):
        return self._normalize_skill_names(values)

    def validate_preferred_skills(self, values):
        return self._normalize_skill_names(values)

    @staticmethod
    def _normalize_skill_names(values):
        normalized = [normalize_name(value) for value in values]
        if any(not value for value in normalized):
            raise serializers.ValidationError("Skill names cannot be blank.")
        if len({value.casefold() for value in normalized}) != len(normalized):
            raise serializers.ValidationError("Skill names must be unique.")
        return normalized

    def validate(self, attrs):
        salary_min = attrs.get("salary_min", getattr(self.instance, "salary_min", None))
        salary_max = attrs.get("salary_max", getattr(self.instance, "salary_max", None))
        if salary_min is not None and salary_max is not None and salary_min > salary_max:
            raise serializers.ValidationError(
                {"salary_max": "Salary maximum must be at least the minimum."}
            )

        deadline = attrs.get("application_deadline")
        if deadline and deadline < timezone.localdate():
            raise serializers.ValidationError(
                {"application_deadline": "The application deadline cannot be in the past."}
            )

        required_names = attrs.get("required_skills")
        preferred_names = attrs.get("preferred_skills")
        if self.instance:
            if required_names is None:
                required_names = list(
                    self.instance.job_skills.filter(
                        requirement_type=JobSkill.RequirementType.REQUIRED
                    ).values_list("skill__name", flat=True)
                )
            if preferred_names is None:
                preferred_names = list(
                    self.instance.job_skills.filter(
                        requirement_type=JobSkill.RequirementType.PREFERRED
                    ).values_list("skill__name", flat=True)
                )
        else:
            required_names = required_names or []
            preferred_names = preferred_names or []

        if not required_names:
            raise serializers.ValidationError(
                {"required_skills": "Add at least one required skill."}
            )
        required_set = {name.casefold() for name in required_names}
        preferred_set = {name.casefold() for name in preferred_names}
        if required_set & preferred_set:
            raise serializers.ValidationError(
                "A skill cannot be both required and preferred."
            )
        return attrs

    def to_representation(self, instance):
        data = super().to_representation(instance)
        job_skills = list(instance.job_skills.all())
        data["required_skills"] = [
            entry.skill.name
            for entry in job_skills
            if entry.requirement_type == JobSkill.RequirementType.REQUIRED
        ]
        data["preferred_skills"] = [
            entry.skill.name
            for entry in job_skills
            if entry.requirement_type == JobSkill.RequirementType.PREFERRED
        ]
        return data

    @staticmethod
    def _replace_skills(job, names, requirement_type):
        JobSkill.objects.filter(job=job, requirement_type=requirement_type).delete()
        JobSkill.objects.bulk_create(
            [
                JobSkill(
                    job=job,
                    skill=get_or_create_skill(name),
                    requirement_type=requirement_type,
                )
                for name in names
            ]
        )

    @transaction.atomic
    def create(self, validated_data):
        required_names = validated_data.pop("required_skills", [])
        preferred_names = validated_data.pop("preferred_skills", [])
        job = Job.objects.create(**validated_data)
        self._replace_skills(job, required_names, JobSkill.RequirementType.REQUIRED)
        self._replace_skills(job, preferred_names, JobSkill.RequirementType.PREFERRED)
        return job

    @transaction.atomic
    def update(self, instance, validated_data):
        required_names = validated_data.pop("required_skills", None)
        preferred_names = validated_data.pop("preferred_skills", None)
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.full_clean(exclude=("company", "created_by"))
        instance.save()
        if required_names is not None:
            self._replace_skills(instance, required_names, JobSkill.RequirementType.REQUIRED)
        if preferred_names is not None:
            self._replace_skills(instance, preferred_names, JobSkill.RequirementType.PREFERRED)
        return instance
