from rest_framework import serializers

from apps.notifications.models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    application_id = serializers.IntegerField(read_only=True)
    job_title = serializers.CharField(source="application.job.title", read_only=True)
    company_name = serializers.CharField(
        source="application.job.company.name",
        read_only=True,
    )

    class Meta:
        model = Notification
        fields = (
            "id",
            "notification_type",
            "message",
            "application_id",
            "job_title",
            "company_name",
            "is_read",
            "read_at",
            "created_at",
        )
        read_only_fields = fields
