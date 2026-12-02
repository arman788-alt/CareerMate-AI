from django.db import IntegrityError, transaction
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.exceptions import APIException, NotFound, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.accounts.permissions import IsRecruiter, IsStudent
from apps.applications.models import ApplicationStatusHistory, JobApplication
from apps.applications.serializers import (
    ApplicationStatusSerializer,
    ApplyForJobSerializer,
    CandidateApplicationSerializer,
    RecruiterApplicationSerializer,
)
from apps.companies.models import CompanyMembership
from apps.jobs.models import Job
from apps.jobs.services import get_public_jobs
from apps.notifications.services import (
    notify_application_status_changed,
    notify_application_submitted,
)
from apps.profiles.models import StudentProfile


class Conflict(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "This request conflicts with the current application state."
    default_code = "conflict"


class ApplyForJobView(APIView):
    permission_classes = (IsAuthenticated, IsStudent)
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "application_submit"

    def post(self, request, job_id):
        profile = get_object_or_404(StudentProfile, user=request.user)
        job = get_object_or_404(get_public_jobs(), pk=job_id)
        if JobApplication.objects.filter(job=job, candidate=profile).exists():
            raise Conflict("You have already applied to this job.")

        serializer = ApplyForJobSerializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                application = JobApplication.objects.create(
                    job=job,
                    candidate=profile,
                    resume=serializer.validated_data.get("resume"),
                    cover_letter=serializer.validated_data.get("cover_letter", ""),
                )
                ApplicationStatusHistory.objects.create(
                    application=application,
                    from_status="",
                    to_status=application.status,
                    changed_by=request.user,
                )
                notify_application_submitted(application, actor=request.user)
        except IntegrityError as error:
            # The database uniqueness constraint also handles simultaneous requests.
            raise Conflict("You have already applied to this job.") from error

        return Response(
            CandidateApplicationSerializer(
                application,
                context={"request": request},
            ).data,
            status=status.HTTP_201_CREATED,
        )


class CandidateApplicationQueryMixin:
    permission_classes = (IsAuthenticated, IsStudent)

    def get_profile(self):
        try:
            return self.request.user.student_profile
        except StudentProfile.DoesNotExist as error:
            raise NotFound("Create your student profile first.") from error

    def get_queryset(self):
        return (
            JobApplication.objects.filter(candidate=self.get_profile())
            .select_related("job__company", "resume")
            .prefetch_related("status_history")
        )


class CandidateApplicationListView(
    CandidateApplicationQueryMixin,
    generics.ListAPIView,
):
    serializer_class = CandidateApplicationSerializer


class CandidateApplicationDetailView(
    CandidateApplicationQueryMixin,
    generics.RetrieveAPIView,
):
    serializer_class = CandidateApplicationSerializer


class WithdrawApplicationView(CandidateApplicationQueryMixin, APIView):
    def post(self, request, pk):
        application = get_object_or_404(self.get_queryset(), pk=pk)
        allowed_statuses = {
            JobApplication.Status.SUBMITTED,
            JobApplication.Status.UNDER_REVIEW,
            JobApplication.Status.SHORTLISTED,
        }
        if application.status not in allowed_statuses:
            raise ValidationError("This application can no longer be withdrawn.")

        previous_status = application.status
        with transaction.atomic():
            application.status = JobApplication.Status.WITHDRAWN
            application.save(update_fields=("status", "updated_at"))
            ApplicationStatusHistory.objects.create(
                application=application,
                from_status=previous_status,
                to_status=application.status,
                changed_by=request.user,
            )
            notify_application_status_changed(application, actor=request.user)
        application.refresh_from_db()

        return Response(
            CandidateApplicationSerializer(
                application,
                context={"request": request},
            ).data
        )


class RecruiterApplicationQueryMixin:
    permission_classes = (IsAuthenticated, IsRecruiter)

    def get_queryset(self):
        return (
            JobApplication.objects.filter(
                job__company__memberships__user=self.request.user,
                job__company__memberships__is_active=True,
                job__company__memberships__role__in=(
                    CompanyMembership.Role.OWNER,
                    CompanyMembership.Role.RECRUITER,
                ),
            )
            .select_related(
                "job__company",
                "candidate__user",
                "candidate__department__university",
                "resume",
            )
            .prefetch_related(
                "status_history",
                "candidate__profile_skills__skill",
            )
            .distinct()
        )


class RecruiterJobApplicationsView(
    RecruiterApplicationQueryMixin,
    generics.ListAPIView,
):
    serializer_class = RecruiterApplicationSerializer

    def get_queryset(self):
        return super().get_queryset().filter(job_id=self.kwargs["job_id"])


class RecruiterApplicationDetailView(
    RecruiterApplicationQueryMixin,
    generics.RetrieveAPIView,
):
    serializer_class = RecruiterApplicationSerializer


class RecruiterApplicationStatusView(RecruiterApplicationQueryMixin, APIView):
    def patch(self, request, pk):
        application = get_object_or_404(self.get_queryset(), pk=pk)
        serializer = ApplicationStatusSerializer(
            application,
            data=request.data,
        )
        serializer.is_valid(raise_exception=True)
        new_status = serializer.validated_data["status"]
        previous_status = application.status

        with transaction.atomic():
            application.status = new_status
            application.save(update_fields=("status", "updated_at"))
            ApplicationStatusHistory.objects.create(
                application=application,
                from_status=previous_status,
                to_status=new_status,
                changed_by=request.user,
            )
            notify_application_status_changed(application, actor=request.user)
        application.refresh_from_db()

        return Response(
            RecruiterApplicationSerializer(
                application,
                context={"request": request},
            ).data
        )


class RecruiterApplicationResumeView(RecruiterApplicationQueryMixin, APIView):
    def get(self, request, pk):
        application = get_object_or_404(self.get_queryset(), pk=pk)
        if not application.resume_id:
            raise NotFound("This application has no resume attached.")
        try:
            application.resume.file.open("rb")
        except OSError as error:
            raise NotFound("The resume file is unavailable.") from error

        response = FileResponse(
            application.resume.file,
            as_attachment=True,
            filename=application.resume.original_filename,
            content_type="application/pdf",
        )
        response["Cache-Control"] = "private, no-store"
        response["X-Content-Type-Options"] = "nosniff"
        return response
