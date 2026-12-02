from rest_framework import serializers

from apps.jobs.models import Job
from apps.jobs.serializers import JobSerializer
from apps.profiles.models import Resume


class AIInputSerializer(serializers.Serializer):
    consent_to_external_ai = serializers.BooleanField(required=True)

    def validate_text(self, value):
        value = " ".join(value.split())
        if "\x00" in value:
            raise serializers.ValidationError("Invalid text content.")
        return value

    def validate(self, attrs):
        if not attrs.get("consent_to_external_ai"):
            raise serializers.ValidationError({
                "consent_to_external_ai": "Consent is required before sending profile or resume data to the configured AI provider."
            })
        return attrs


class ResumeRequestSerializer(AIInputSerializer):
    resume_id = serializers.IntegerField(min_value=1)
    target_role = serializers.CharField(max_length=120, required=False, allow_blank=True)

    def validate_target_role(self, value):
        return self.validate_text(value)


class CareerRequestSerializer(AIInputSerializer):
    question = serializers.CharField(max_length=1200, required=False, allow_blank=True)

    def validate_question(self, value):
        return self.validate_text(value)


class RoadmapRequestSerializer(AIInputSerializer):
    target_role = serializers.CharField(max_length=120, trim_whitespace=True)
    job_id = serializers.IntegerField(min_value=1, required=False)
    timeframe_weeks = serializers.IntegerField(min_value=1, max_value=52, default=12)
    hours_per_week = serializers.IntegerField(min_value=1, max_value=80, default=6)

    def validate_target_role(self, value):
        return self.validate_text(value)


class ImprovementRequestSerializer(ResumeRequestSerializer):
    focus_areas = serializers.ListField(
        child=serializers.CharField(max_length=80), required=False, max_length=8
    )

    def validate_focus_areas(self, values):
        return [self.validate_text(value) for value in values]


class ComparisonRequestSerializer(AIInputSerializer):
    resume_id = serializers.IntegerField(min_value=1)
    job_id = serializers.IntegerField(min_value=1)


class SkillGapRequestSerializer(serializers.Serializer):
    job_id = serializers.IntegerField(min_value=1)


class JobMatchSerializer(serializers.Serializer):
    job = JobSerializer(read_only=True)
    match_score = serializers.IntegerField(min_value=0, max_value=100)
    matched_required_skills = serializers.ListField(child=serializers.CharField())
    missing_required_skills = serializers.ListField(child=serializers.CharField())
    matched_preferred_skills = serializers.ListField(child=serializers.CharField())
    score_factors = serializers.DictField(child=serializers.IntegerField(min_value=0, max_value=100))


class StrictOutputSerializer(serializers.Serializer):
    def to_internal_value(self, data):
        if not isinstance(data, dict) or set(data) != set(self.fields):
            raise serializers.ValidationError({
                "non_field_errors": ["AI returned an unexpected response format."]
            })
        return super().to_internal_value(data)


class CareerPathOutput(StrictOutputSerializer):
    title = serializers.CharField(max_length=120)
    reason = serializers.CharField(max_length=500)
    skills_to_develop = serializers.ListField(child=serializers.CharField(max_length=80), max_length=12)


class RoadmapStepOutput(StrictOutputSerializer):
    week = serializers.IntegerField(min_value=1, max_value=52)
    focus = serializers.CharField(max_length=180)
    skills = serializers.ListField(child=serializers.CharField(max_length=80), max_length=10)
    activities = serializers.ListField(child=serializers.CharField(max_length=300), max_length=8)


class ResumeSuggestionOutput(StrictOutputSerializer):
    section = serializers.CharField(max_length=80)
    issue = serializers.CharField(max_length=300)
    suggestion = serializers.CharField(max_length=500)


class ResumeAnalysisOutput(StrictOutputSerializer):
    summary = serializers.CharField(max_length=1200)
    strengths = serializers.ListField(child=serializers.CharField(max_length=300), max_length=8)
    improvement_areas = serializers.ListField(child=serializers.CharField(max_length=300), max_length=8)
    skills_detected = serializers.ListField(child=serializers.CharField(max_length=80), max_length=30)
    target_role_fit = serializers.CharField(max_length=500)


class CareerOutput(StrictOutputSerializer):
    career_paths = CareerPathOutput(many=True, max_length=6)
    next_steps = serializers.ListField(child=serializers.CharField(max_length=300), max_length=10)


class RoadmapOutput(StrictOutputSerializer):
    target_role = serializers.CharField(max_length=120)
    steps = RoadmapStepOutput(many=True, max_length=52)


class ImprovementOutput(StrictOutputSerializer):
    suggestions = ResumeSuggestionOutput(many=True, max_length=12)
    rewritten_bullets = serializers.ListField(child=serializers.CharField(max_length=500), max_length=10)


class ComparisonOutput(StrictOutputSerializer):
    match_summary = serializers.CharField(max_length=1200)
    matched_skills = serializers.ListField(child=serializers.CharField(max_length=80), max_length=30)
    missing_skills = serializers.ListField(child=serializers.CharField(max_length=80), max_length=30)
    education_match = serializers.CharField(max_length=500)
    experience_match = serializers.CharField(max_length=500)
    suggested_actions = serializers.ListField(child=serializers.CharField(max_length=300), max_length=10)


def get_owned_resume(user, resume_id):
    return Resume.objects.filter(profile__user=user, pk=resume_id).first()


def get_public_job(job_id):
    from apps.jobs.services import get_public_jobs
    return get_public_jobs().filter(pk=job_id).first()
