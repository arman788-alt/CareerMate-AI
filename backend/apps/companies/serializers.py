from django.db import transaction
from rest_framework import serializers

from apps.companies.models import Company, CompanyMembership


class CompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = (
            "id",
            "name",
            "description",
            "website",
            "location",
            "is_active",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "is_active", "created_at", "updated_at")

    def validate_name(self, value):
        normalized_name = " ".join(value.split())
        if not normalized_name:
            raise serializers.ValidationError("Company name cannot be blank.")
        return normalized_name


class CompanyCreateSerializer(CompanySerializer):
    @transaction.atomic
    def create(self, validated_data):
        owner = validated_data.pop("owner")
        company = Company.objects.create(**validated_data)
        CompanyMembership.objects.create(
            company=company,
            user=owner,
            role=CompanyMembership.Role.OWNER,
        )
        return company


class CompanyMemberSerializer(serializers.ModelSerializer):
    """Safe company team representation, without private user fields."""

    user_id = serializers.IntegerField(source="user.id", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)
    full_name = serializers.CharField(source="user.full_name", read_only=True)

    class Meta:
        model = CompanyMembership
        fields = (
            "id",
            "user_id",
            "email",
            "full_name",
            "role",
            "is_active",
            "created_at",
        )
        read_only_fields = fields


class CompanyMemberCreateSerializer(serializers.Serializer):
    """Validate a direct add of an existing recruiter by email."""

    email = serializers.EmailField()
    role = serializers.ChoiceField(
        choices=(
            CompanyMembership.Role.RECRUITER,
            CompanyMembership.Role.VIEWER,
        ),
        default=CompanyMembership.Role.RECRUITER,
    )

    def validate_email(self, value):
        return value.strip().lower()


class CompanyMemberUpdateSerializer(serializers.Serializer):
    """Allow the owner to change a member's role or active state."""

    role = serializers.ChoiceField(
        choices=CompanyMembership.Role.choices,
        required=False,
    )
    is_active = serializers.BooleanField(required=False)

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError(
                "Provide a role or active state to update."
            )
        return attrs
