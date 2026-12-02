from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import filters, generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from django_filters.rest_framework import DjangoFilterBackend

from apps.accounts.permissions import IsRecruiter
from apps.companies.models import Company, CompanyMembership
from apps.jobs.models import Job, JobSkill
from apps.jobs.services import get_public_jobs
from apps.jobs.serializers import JobSerializer


class JobListView(generics.ListAPIView):
    serializer_class = JobSerializer
    permission_classes = (AllowAny,)
    filter_backends = (DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter)
    filterset_fields = (
        "employment_type",
        "experience_level",
        "work_mode",
        "location",
    )
    search_fields = (
        "title",
        "description",
        "location",
        "company__name",
        "job_skills__skill__name",
    )
    ordering_fields = (
        "created_at",
        "application_deadline",
        "salary_min",
        "salary_max",
        "title",
    )
    ordering = ("-created_at",)

    def get_queryset(self):
        return get_public_jobs()


class JobDetailView(generics.RetrieveAPIView):
    serializer_class = JobSerializer
    permission_classes = (AllowAny,)

    def get_queryset(self):
        return get_public_jobs()


class CompanyJobCreateView(generics.CreateAPIView):
    serializer_class = JobSerializer
    permission_classes = (IsAuthenticated, IsRecruiter)

    def get_company(self):
        return get_object_or_404(
            Company.objects.filter(
                is_active=True,
                memberships__user=self.request.user,
                memberships__is_active=True,
                memberships__role__in=(
                    CompanyMembership.Role.OWNER,
                    CompanyMembership.Role.RECRUITER,
                ),
            ),
            pk=self.kwargs["company_id"],
        )

    def perform_create(self, serializer):
        serializer.save(company=self.get_company(), created_by=self.request.user)


class RecruiterJobQueryMixin:
    permission_classes = (IsAuthenticated, IsRecruiter)

    def get_queryset(self):
        return (
            Job.objects.filter(
                company__memberships__user=self.request.user,
                company__memberships__is_active=True,
                company__memberships__role__in=(
                    CompanyMembership.Role.OWNER,
                    CompanyMembership.Role.RECRUITER,
                ),
            )
            .select_related("company")
            .prefetch_related("job_skills__skill")
            .distinct()
        )


class RecruiterJobListView(RecruiterJobQueryMixin, generics.ListAPIView):
    serializer_class = JobSerializer


class RecruiterJobDetailView(
    RecruiterJobQueryMixin,
    generics.RetrieveUpdateDestroyAPIView,
):
    serializer_class = JobSerializer

    def perform_update(self, serializer):
        if serializer.instance.status == Job.Status.ARCHIVED:
            raise ValidationError("Archived jobs cannot be edited.")
        serializer.save()

    def perform_destroy(self, instance):
        # Preserve applicant and status history records when a posting is removed.
        instance.status = Job.Status.ARCHIVED
        instance.save(update_fields=("status", "updated_at"))


class RecruiterJobActionView(RecruiterJobQueryMixin, APIView):
    target_status = None

    def post(self, request, pk):
        job = get_object_or_404(self.get_queryset(), pk=pk)
        if self.target_status == Job.Status.PUBLISHED:
            if job.status != Job.Status.DRAFT:
                raise ValidationError("Only draft jobs can be published.")
            if not job.company.is_active:
                raise ValidationError("Jobs for inactive companies cannot be published.")
            if (
                job.application_deadline
                and job.application_deadline < timezone.localdate()
            ):
                raise ValidationError("The application deadline has passed.")
            if not job.job_skills.filter(
                requirement_type=JobSkill.RequirementType.REQUIRED
            ).exists():
                raise ValidationError("Add at least one required skill before publishing.")
            job.published_at = timezone.now()
            job.status = Job.Status.PUBLISHED
            job.save(update_fields=("published_at", "status", "updated_at"))
        elif self.target_status == Job.Status.CLOSED:
            if job.status not in (Job.Status.DRAFT, Job.Status.PUBLISHED):
                raise ValidationError("This job cannot be closed from its current status.")
            job.status = Job.Status.CLOSED
            job.save(update_fields=("status", "updated_at"))

        return Response(JobSerializer(job, context={"request": request}).data)


class PublishJobView(RecruiterJobActionView):
    target_status = Job.Status.PUBLISHED


class CloseJobView(RecruiterJobActionView):
    target_status = Job.Status.CLOSED
