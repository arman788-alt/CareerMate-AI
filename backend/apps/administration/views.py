from django.db import transaction
from django_filters.rest_framework import DjangoFilterBackend
from django.shortcuts import get_object_or_404
from rest_framework import filters, generics
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db.models import Count, Q
from rest_framework.filters import SearchFilter
from rest_framework.permissions import IsAuthenticated

from apps.accounts.models import User
from apps.accounts.permissions import IsAdministrator
from apps.administration.analytics import get_admin_analytics_summary
from apps.administration.models import AuditEvent
from apps.administration.serializers import (
    AdminAuditEventSerializer,
    AdminCompanySerializer,
    AdminCompanyStatusSerializer,
    AdminJobSerializer,
    AdminJobStatusSerializer,
    AdminUserSerializer,
    AdminUserUpdateSerializer,
)
from apps.administration.services import (
    record_company_status_update,
    record_job_status_update,
    record_user_update,
)
from apps.companies.models import Company
from apps.jobs.models import Job


class AdminUserListView(generics.ListAPIView):
    queryset = User.objects.all().order_by("-created_at", "-pk")
    serializer_class = AdminUserSerializer
    permission_classes = (IsAuthenticated, IsAdministrator)
    filter_backends = (SearchFilter, DjangoFilterBackend)
    search_fields = ("email", "full_name")
    filterset_fields = ("role", "is_active")


class AdminUserDetailView(generics.RetrieveUpdateAPIView):
    queryset = User.objects.all()
    permission_classes = (IsAuthenticated, IsAdministrator)
    http_method_names = ("get", "patch", "head", "options")

    def get_serializer_class(self):
        if self.request.method == "PATCH":
            return AdminUserUpdateSerializer
        return AdminUserSerializer

    @transaction.atomic
    def perform_update(self, serializer):
        target = serializer.instance
        fields = serializer.validated_data.keys()
        previous_values = {field: getattr(target, field) for field in fields}
        updated = serializer.save()
        new_values = {field: getattr(updated, field) for field in fields}
        record_user_update(self.request.user, updated, previous_values, new_values)


class AdminCompanyListView(generics.ListAPIView):
    serializer_class = AdminCompanySerializer
    permission_classes = (IsAuthenticated, IsAdministrator)
    filter_backends = (filters.SearchFilter, DjangoFilterBackend)
    search_fields = ("name", "location")
    filterset_fields = ("is_active",)

    def get_queryset(self):
        return Company.objects.annotate(
            recruiter_count=Count(
                "memberships",
                filter=Q(
                    memberships__is_active=True,
                    memberships__role__in=("owner", "recruiter"),
                ),
                distinct=True,
            )
        ).order_by("name", "pk")


class AdminCompanyStatusView(APIView):
    permission_classes = (IsAuthenticated, IsAdministrator)

    @transaction.atomic
    def patch(self, request, pk):
        company = get_object_or_404(Company.objects.select_for_update(), pk=pk)
        serializer = AdminCompanyStatusSerializer(company, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        previous_status = company.is_active
        company = serializer.save()
        record_company_status_update(request.user, company, previous_status, company.is_active)
        return Response(AdminCompanySerializer(company, context={"request": request}).data)


class AdminJobListView(generics.ListAPIView):
    serializer_class = AdminJobSerializer
    permission_classes = (IsAuthenticated, IsAdministrator)
    filter_backends = (filters.SearchFilter, DjangoFilterBackend, filters.OrderingFilter)
    search_fields = ("title", "company__name", "location")
    filterset_fields = ("status", "company_id")
    ordering_fields = ("created_at", "application_deadline", "title")
    ordering = ("-created_at",)

    def get_queryset(self):
        return Job.objects.select_related("company")


class AdminJobStatusView(APIView):
    permission_classes = (IsAuthenticated, IsAdministrator)

    @transaction.atomic
    def patch(self, request, pk):
        job = get_object_or_404(
            Job.objects.select_for_update().select_related("company"), pk=pk
        )
        serializer = AdminJobStatusSerializer(job, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        previous_status = job.status
        job = serializer.save()
        record_job_status_update(request.user, job, previous_status, job.status)
        return Response(AdminJobSerializer(job).data)


class AdminAnalyticsSummaryView(APIView):
    permission_classes = (IsAuthenticated, IsAdministrator)

    def get(self, request):
        return Response(get_admin_analytics_summary())


class AdminAuditEventListView(generics.ListAPIView):
    serializer_class = AdminAuditEventSerializer
    permission_classes = (IsAuthenticated, IsAdministrator)
    filter_backends = (filters.SearchFilter, DjangoFilterBackend, filters.OrderingFilter)
    search_fields = ("entity_id", "actor__full_name")
    filterset_fields = ("action", "entity_type")
    ordering_fields = ("created_at", "action", "entity_type")
    ordering = ("-created_at", "-pk")

    def get_queryset(self):
        return AuditEvent.objects.select_related("actor")
