from pathlib import Path

from django.db import transaction
from django.utils import timezone
from rest_framework import serializers
from rest_framework.reverse import reverse

from apps.profiles.models import (
    CareerInterest,
    Department,
    Education,
    ProfileSkill,
    Project,
    Resume,
    Skill,
    StudentProfile,
    University,
    WorkExperience,
    normalize_name,
    validate_pdf_file,
)
from apps.profiles.services import get_or_create_skill


def get_or_create_university(name):
    normalized_name = normalize_name(name)
    university = University.objects.filter(name__iexact=normalized_name).first()
    if university:
        return university
    return University.objects.create(name=normalized_name)


def get_or_create_department(university, name):
    normalized_name = normalize_name(name)
    department = Department.objects.filter(
        university=university,
        name__iexact=normalized_name,
    ).first()
    if department:
        return department
    return Department.objects.create(university=university, name=normalized_name)


def get_or_create_interest(name):
    normalized_name = normalize_name(name)
    interest = CareerInterest.objects.filter(name__iexact=normalized_name).first()
    if interest:
        return interest
    return CareerInterest.objects.create(name=normalized_name)


class SkillSerializer(serializers.ModelSerializer):
    """Public catalogue entry: a normalized skill name only."""

    class Meta:
        model = Skill
        fields = ("id", "name")
        read_only_fields = fields


class ProfileSkillSerializer(serializers.ModelSerializer):
    skill = serializers.CharField(source="skill.name", read_only=True)
    skill_name = serializers.CharField(
        write_only=True,
        max_length=80,
        required=False,
    )

    class Meta:
        model = ProfileSkill
        fields = ("id", "skill", "skill_name", "proficiency", "created_at")
        read_only_fields = ("id", "skill", "created_at")

    def validate_skill_name(self, value):
        normalized_name = normalize_name(value)
        if not normalized_name:
            raise serializers.ValidationError("Skill name cannot be blank.")
        return normalized_name

    def create(self, validated_data):
        profile = validated_data.pop("profile")
        skill_name = validated_data.pop("skill_name", None)
        if not skill_name:
            raise serializers.ValidationError(
                {"skill_name": "This field is required when adding a skill."}
            )
        skill = get_or_create_skill(skill_name)
        if ProfileSkill.objects.filter(profile=profile, skill=skill).exists():
            raise serializers.ValidationError(
                {"skill_name": "This skill is already on your profile."}
            )
        return ProfileSkill.objects.create(profile=profile, skill=skill, **validated_data)

    def update(self, instance, validated_data):
        skill_name = validated_data.pop("skill_name", None)
        if skill_name:
            skill = get_or_create_skill(skill_name)
            if ProfileSkill.objects.filter(
                profile=instance.profile,
                skill=skill,
            ).exclude(pk=instance.pk).exists():
                raise serializers.ValidationError(
                    {"skill_name": "This skill is already on your profile."}
                )
            instance.skill = skill
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.save()
        return instance


class EducationSerializer(serializers.ModelSerializer):
    university = serializers.CharField(source="university.name", read_only=True)
    department = serializers.CharField(
        source="department.name",
        read_only=True,
        allow_null=True,
    )
    university_name = serializers.CharField(
        write_only=True,
        max_length=180,
        required=False,
    )
    department_name = serializers.CharField(
        write_only=True,
        max_length=160,
        required=False,
        allow_blank=True,
    )

    class Meta:
        model = Education
        fields = (
            "id",
            "university",
            "department",
            "university_name",
            "department_name",
            "qualification",
            "field_of_study",
            "start_year",
            "graduation_year",
            "cgpa",
            "is_current",
            "description",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "university", "department", "created_at", "updated_at")

    def validate(self, attrs):
        university_name = attrs.get("university_name")
        department_name = attrs.get("department_name")

        if self.instance is None and not university_name:
            raise serializers.ValidationError(
                {"university_name": "This field is required."}
            )
        if department_name and not university_name and self.instance is None:
            raise serializers.ValidationError(
                {"university_name": "Select a university for this department."}
            )

        start_year = attrs.get("start_year", getattr(self.instance, "start_year", None))
        graduation_year = attrs.get(
            "graduation_year",
            getattr(self.instance, "graduation_year", None),
        )
        if graduation_year and start_year and graduation_year < start_year:
            raise serializers.ValidationError(
                {"graduation_year": "Graduation year cannot be before the start year."}
            )

        current_year = timezone.now().year
        for field_name in ("start_year", "graduation_year"):
            year = attrs.get(field_name)
            if year and year > current_year + 10:
                raise serializers.ValidationError(
                    {field_name: "Year is too far in the future."}
                )
        return attrs

    def create(self, validated_data):
        university = get_or_create_university(validated_data.pop("university_name"))
        department_name = validated_data.pop("department_name", "")
        department = (
            get_or_create_department(university, department_name)
            if department_name
            else None
        )
        validated_data["university"] = university
        return Education.objects.create(department=department, **validated_data)

    def update(self, instance, validated_data):
        university_name = validated_data.pop("university_name", None)
        department_name = validated_data.pop("department_name", None)
        if university_name:
            instance.university = get_or_create_university(university_name)
            instance.department = (
                get_or_create_department(instance.university, department_name)
                if department_name
                else None
            )
        elif department_name:
            instance.department = get_or_create_department(
                instance.university,
                department_name,
            )

        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.full_clean(exclude=("profile",))
        instance.save()
        return instance


class WorkExperienceSerializer(serializers.ModelSerializer):
    class Meta:
        model = WorkExperience
        fields = (
            "id",
            "company_name",
            "job_title",
            "description",
            "start_date",
            "end_date",
            "is_current",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")

    def validate(self, attrs):
        start_date = attrs.get("start_date", getattr(self.instance, "start_date", None))
        end_date = attrs.get("end_date", getattr(self.instance, "end_date", None))
        is_current = attrs.get("is_current", getattr(self.instance, "is_current", False))
        if is_current and end_date:
            raise serializers.ValidationError(
                {"end_date": "Current work experience cannot have an end date."}
            )
        if end_date and start_date and end_date < start_date:
            raise serializers.ValidationError(
                {"end_date": "End date cannot be before start date."}
            )
        return attrs


class ProjectSerializer(serializers.ModelSerializer):
    skills = serializers.SerializerMethodField()
    skill_names = serializers.ListField(
        child=serializers.CharField(max_length=80),
        write_only=True,
        required=False,
        max_length=30,
    )

    class Meta:
        model = Project
        fields = (
            "id",
            "title",
            "description",
            "project_url",
            "repository_url",
            "skills",
            "skill_names",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "skills", "created_at", "updated_at")

    def get_skills(self, obj):
        return list(obj.skills.values_list("name", flat=True))

    def validate_skill_names(self, values):
        normalized = [normalize_name(value) for value in values]
        if any(not value for value in normalized):
            raise serializers.ValidationError("Skill names cannot be blank.")
        if len({value.casefold() for value in normalized}) != len(normalized):
            raise serializers.ValidationError("Skill names must be unique.")
        return normalized

    def create(self, validated_data):
        skill_names = validated_data.pop("skill_names", [])
        project = Project.objects.create(**validated_data)
        project.skills.set(get_or_create_skill(name) for name in skill_names)
        return project

    def update(self, instance, validated_data):
        skill_names = validated_data.pop("skill_names", None)
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.save()
        if skill_names is not None:
            instance.skills.set(get_or_create_skill(name) for name in skill_names)
        return instance


class ResumeSerializer(serializers.ModelSerializer):
    file = serializers.FileField(write_only=True, validators=(validate_pdf_file,))
    download_url = serializers.SerializerMethodField()

    class Meta:
        model = Resume
        fields = ("id", "file", "original_filename", "download_url", "uploaded_at")
        read_only_fields = ("id", "original_filename", "download_url", "uploaded_at")

    def get_download_url(self, obj):
        request = self.context.get("request")
        return reverse(
            "profiles:resume-download",
            kwargs={"pk": obj.pk},
            request=request,
        )

    def create(self, validated_data):
        uploaded_file = validated_data["file"]
        validated_data["original_filename"] = Path(
            uploaded_file.name.replace("\\", "/")
        ).name
        return Resume.objects.create(**validated_data)


class StudentProfileSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(max_length=120, required=False)
    university = serializers.CharField(source="department.university.name", read_only=True)
    department = serializers.CharField(source="department.name", read_only=True)
    university_name = serializers.CharField(
        write_only=True,
        max_length=180,
        required=False,
    )
    department_name = serializers.CharField(
        write_only=True,
        max_length=160,
        required=False,
    )
    career_interests = serializers.ListField(
        child=serializers.CharField(max_length=100),
        required=False,
        max_length=20,
        write_only=True,
    )
    skills = ProfileSkillSerializer(source="profile_skills", many=True, read_only=True)
    education = EducationSerializer(source="education_history", many=True, read_only=True)
    work_experience = WorkExperienceSerializer(
        source="work_experiences",
        many=True,
        read_only=True,
    )
    projects = ProjectSerializer(many=True, read_only=True)
    resumes = ResumeSerializer(many=True, read_only=True)

    class Meta:
        model = StudentProfile
        fields = (
            "id",
            "full_name",
            "university",
            "department",
            "university_name",
            "department_name",
            "phone_number",
            "location",
            "headline",
            "summary",
            "cgpa",
            "graduation_year",
            "portfolio_url",
            "career_interests",
            "skills",
            "education",
            "work_experience",
            "projects",
            "resumes",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "university",
            "department",
            "skills",
            "education",
            "work_experience",
            "projects",
            "resumes",
            "created_at",
            "updated_at",
        )

    def validate(self, attrs):
        has_university = "university_name" in attrs
        has_department = "department_name" in attrs
        if self.instance is None and not (has_university and has_department):
            raise serializers.ValidationError(
                {
                    "university_name": "University and department are required to create a profile.",
                    "department_name": "University and department are required to create a profile.",
                }
            )
        if has_university != has_department:
            raise serializers.ValidationError(
                "Provide university_name and department_name together."
            )

        current_year = timezone.now().year
        graduation_year = attrs.get("graduation_year")
        if graduation_year and graduation_year > current_year + 10:
            raise serializers.ValidationError(
                {"graduation_year": "Graduation year is too far in the future."}
            )

        interests = attrs.get("career_interests")
        if interests is not None:
            normalized = [normalize_name(value) for value in interests]
            if any(not value for value in normalized):
                raise serializers.ValidationError(
                    {"career_interests": "Career interests cannot be blank."}
                )
            if len({value.casefold() for value in normalized}) != len(normalized):
                raise serializers.ValidationError(
                    {"career_interests": "Career interests must be unique."}
                )
            attrs["career_interests"] = normalized
        return attrs

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["full_name"] = instance.user.full_name
        data["career_interests"] = list(
            instance.career_interests.values_list("name", flat=True)
        )
        return data

    @transaction.atomic
    def create(self, validated_data):
        full_name = validated_data.pop("full_name", None)
        user = validated_data.pop("user")
        if full_name is not None:
            user.full_name = full_name
            user.save(update_fields=("full_name", "updated_at"))
        university_name = validated_data.pop("university_name")
        department_name = validated_data.pop("department_name")
        interest_names = validated_data.pop("career_interests", [])
        university = get_or_create_university(university_name)
        department = get_or_create_department(university, department_name)
        profile = StudentProfile.objects.create(
            user=user,
            department=department,
            **validated_data,
        )
        profile.career_interests.set(
            get_or_create_interest(name) for name in interest_names
        )
        return profile

    @transaction.atomic
    def update(self, instance, validated_data):
        full_name = validated_data.pop("full_name", None)
        university_name = validated_data.pop("university_name", None)
        department_name = validated_data.pop("department_name", None)
        interest_names = validated_data.pop("career_interests", None)

        if university_name is not None and department_name is not None:
            university = get_or_create_university(university_name)
            instance.department = get_or_create_department(university, department_name)

        if full_name is not None:
            instance.user.full_name = full_name
            instance.user.save(update_fields=("full_name", "updated_at"))

        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.save()

        if interest_names is not None:
            instance.career_interests.set(
                get_or_create_interest(name) for name in interest_names
            )
        return instance
