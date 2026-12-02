from collections.abc import Mapping

from rest_framework import serializers

from apps.accounts.models import User
from apps.companies.models import Company
from apps.jobs.models import Job
from apps.administration.models import AuditEvent


class AdminUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "email", "full_name", "role", "is_active", "created_at")
        read_only_fields = fields


class AdminUserUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("role", "is_active")

    def to_internal_value(self, data):
        if isinstance(data, Mapping):
            unknown_fields = set(data) - set(self.fields)
            if unknown_fields:
                raise serializers.ValidationError({
                    field: "This field cannot be changed here."
                    for field in sorted(unknown_fields)
                })
        return super().to_internal_value(data)

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError("Provide a role or active-state change.")
        user = self.instance
        request_user = self.context["request"].user
        if user.role == User.Role.ADMINISTRATOR or user.is_superuser or user.is_staff:
            raise serializers.ValidationError(
                "Administrator accounts must be managed through Django admin."
            )
        if user.pk == request_user.pk and attrs.get("is_active") is False:
            raise serializers.ValidationError({
                "is_active": "You cannot deactivate your own administrator account."
            })
        if attrs.get("role") == User.Role.ADMINISTRATOR:
            raise serializers.ValidationError({
                "role": "Administrator access cannot be assigned through this API."
            })
        return attrs


class AdminCompanySerializer(serializers.ModelSerializer):
    recruiter_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Company
        fields = ("id", "name", "description", "website", "location", "is_active", "created_at", "recruiter_count")
        read_only_fields = fields


class AdminCompanyStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = ("is_active",)

    def to_internal_value(self, data):
        if isinstance(data, Mapping):
            unknown_fields = set(data) - set(self.fields)
            if unknown_fields:
                raise serializers.ValidationError({
                    field: "This field cannot be changed here."
                    for field in sorted(unknown_fields)
                })
        return super().to_internal_value(data)

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError("Provide an active-state change.")
        return attrs


class AdminJobSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source="company.name", read_only=True)

    class Meta:
        model = Job
        fields = (
            "id", "title", "company_name", "location", "employment_type",
            "status", "application_deadline", "created_at",
        )
        read_only_fields = fields


class AdminJobStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Job
        fields = ("status",)

    def to_internal_value(self, data):
        if isinstance(data, Mapping):
            unknown_fields = set(data) - set(self.fields)
            if unknown_fields:
                raise serializers.ValidationError({
                    field: "This field cannot be changed here."
                    for field in sorted(unknown_fields)
                })
        return super().to_internal_value(data)

    def validate_status(self, new_status):
        job = self.instance
        allowed_transitions = {
            Job.Status.DRAFT: {Job.Status.ARCHIVED},
            Job.Status.PUBLISHED: {Job.Status.CLOSED, Job.Status.ARCHIVED},
            Job.Status.CLOSED: {Job.Status.DRAFT, Job.Status.ARCHIVED},
            Job.Status.ARCHIVED: {Job.Status.DRAFT},
        }
        if new_status not in allowed_transitions[job.status]:
            raise serializers.ValidationError(
                f"A {job.get_status_display().lower()} job cannot be changed to "
                f"{new_status.replace('_', ' ')} by this moderation action."
            )
        return new_status

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError("Provide a moderation status change.")
        return attrs


class AdminAuditEventSerializer(serializers.ModelSerializer):
    actor_name = serializers.CharField(source="actor.full_name", read_only=True, allow_null=True)
    metadata = serializers.SerializerMethodField()

    class Meta:
        model = AuditEvent
        fields = ("id", "actor_name", "action", "entity_type", "entity_id", "metadata", "created_at")
        read_only_fields = fields

    def get_metadata(self, event):
        """Expose only moderation state deltas, never arbitrary stored metadata."""
        safe_metadata = {}
        for key in ("changes", "status", "is_active"):
            value = event.metadata.get(key)
            if not isinstance(value, dict):
                continue
            if key == "changes":
                safe_changes = {}
                for field in ("role", "is_active"):
                    delta = value.get(field)
                    if isinstance(delta, dict) and set(delta).issubset({"from", "to"}):
                        safe_changes[field] = {
                            name: item
                            for name, item in delta.items()
                            if isinstance(item, (str, bool, int)) or item is None
                        }
                if safe_changes:
                    safe_metadata[key] = safe_changes
            elif set(value).issubset({"from", "to"}):
                safe_metadata[key] = {
                    name: item
                    for name, item in value.items()
                    if isinstance(item, (str, bool, int)) or item is None
                }
        return safe_metadata
