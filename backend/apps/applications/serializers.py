from rest_framework import serializers
from rest_framework.reverse import reverse

from apps.applications.models import ApplicationStatusHistory, JobApplication
from apps.jobs.models import Job
from apps.profiles.models import Resume, StudentProfile


class ApplicationJobSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source="company.name", read_only=True)

    class Meta:
        model = Job
        fields = ("id", "title", "company_name", "location", "employment_type")
        read_only_fields = fields


class ApplicationStatusHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ApplicationStatusHistory
        fields = ("from_status", "to_status", "changed_at")
        read_only_fields = fields


class ApplicationResumeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Resume
        fields = ("id", "original_filename", "uploaded_at")
        read_only_fields = fields

class CandidateApplicationSerializer(serializers.ModelSerializer):
    job = ApplicationJobSerializer(read_only=True)
    resume = ApplicationResumeSerializer(read_only=True)
    resume_download_url = serializers.SerializerMethodField()
    status_history = ApplicationStatusHistorySerializer(many=True, read_only=True)

    def get_resume_download_url(self, obj):
        if not obj.resume_id:
            return None
        return reverse(
            "profiles:resume-download",
            kwargs={"pk": obj.resume_id},
            request=self.context.get("request"),
        )

    class Meta:
        model = JobApplication
        fields = (
            "id",
            "job",
            "resume",
            "resume_download_url",
            "cover_letter",
            "status",
            "status_history",
            "submitted_at",
            "updated_at",
        )
        read_only_fields = fields


class ApplyForJobSerializer(serializers.Serializer):
    resume = serializers.PrimaryKeyRelatedField(
        queryset=Resume.objects.all(),
        required=True,
    )
    cover_letter = serializers.CharField(max_length=3000, required=False, allow_blank=True)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if request:
            self.fields["resume"].queryset = Resume.objects.filter(
                profile__user=request.user
            )


class CandidateSummarySerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(source="user.full_name", read_only=True)
    university = serializers.CharField(
        source="department.university.name",
        read_only=True,
    )
    department = serializers.CharField(source="department.name", read_only=True)
    skills = serializers.SerializerMethodField()

    class Meta:
        model = StudentProfile
        fields = ("full_name", "headline", "location", "university", "department", "skills")
        read_only_fields = fields

    def get_skills(self, obj):
        return [
            {"name": profile_skill.skill.name, "proficiency": profile_skill.proficiency}
            for profile_skill in obj.profile_skills.all()
        ]


class RecruiterApplicationSerializer(serializers.ModelSerializer):
    candidate = CandidateSummarySerializer(read_only=True)
    job = ApplicationJobSerializer(read_only=True)
    resume = ApplicationResumeSerializer(read_only=True)
    resume_download_url = serializers.SerializerMethodField()
    status_history = ApplicationStatusHistorySerializer(many=True, read_only=True)

    def get_resume_download_url(self, obj):
        if not obj.resume_id:
            return None
        return reverse(
            "applications:recruiter-application-resume",
            kwargs={"pk": obj.pk},
            request=self.context.get("request"),
        )

    class Meta:
        model = JobApplication
        fields = (
            "id",
            "candidate",
            "job",
            "resume",
            "resume_download_url",
            "cover_letter",
            "status",
            "status_history",
            "submitted_at",
            "updated_at",
        )
        read_only_fields = fields


class ApplicationStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=JobApplication.Status.choices)

    def validate_status(self, new_status):
        current_status = self.instance.status
        allowed_transitions = {
            JobApplication.Status.SUBMITTED: {
                JobApplication.Status.UNDER_REVIEW,
                JobApplication.Status.SHORTLISTED,
                JobApplication.Status.REJECTED,
            },
            JobApplication.Status.UNDER_REVIEW: {
                JobApplication.Status.SHORTLISTED,
                JobApplication.Status.REJECTED,
                JobApplication.Status.HIRED,
            },
            JobApplication.Status.SHORTLISTED: {
                JobApplication.Status.UNDER_REVIEW,
                JobApplication.Status.REJECTED,
                JobApplication.Status.HIRED,
            },
        }
        if new_status not in allowed_transitions.get(current_status, set()):
            raise serializers.ValidationError(
                f"Cannot move an application from {current_status} to {new_status}."
            )
        return new_status
