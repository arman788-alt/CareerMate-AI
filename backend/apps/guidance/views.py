from django.conf import settings
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.exceptions import NotFound
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework.pagination import PageNumberPagination

from apps.accounts.permissions import IsStudent
from apps.guidance.exceptions import AIInputTooLarge, AIServiceError, InvalidResumeError
from apps.guidance.serializers import (
    CareerRequestSerializer,
    ComparisonRequestSerializer,
    ImprovementRequestSerializer,
    RoadmapRequestSerializer,
    ResumeRequestSerializer,
    SkillGapRequestSerializer,
    JobMatchSerializer,
    get_owned_resume,
    get_public_job,
)
from apps.guidance.services import (
    analyze_resume,
    career_guidance,
    compare_resume_job,
    extract_resume_text,
    learning_roadmap,
    resume_improvements,
)
from apps.profiles.models import StudentProfile
from apps.jobs.services import get_public_jobs
from apps.guidance.matching import compare_profile_to_job, rank_jobs_for_profile


class JobRecommendationPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = "page_size"
    max_page_size = 30


class JobRecommendationsView(APIView):
    permission_classes = (IsAuthenticated, IsStudent)

    def get(self, request):
        profile = StudentProfile.objects.filter(user=request.user).first()
        if profile is None:
            raise NotFound("Create your student profile before requesting job recommendations.")
        jobs = list(get_public_jobs()[:500])
        matches = rank_jobs_for_profile(profile, jobs)
        paginator = JobRecommendationPagination()
        page = paginator.paginate_queryset(matches, request, view=self)
        data = JobMatchSerializer(page, many=True).data
        return paginator.get_paginated_response(data)


class SkillGapView(APIView):
    permission_classes = (IsAuthenticated, IsStudent)

    def post(self, request):
        serializer = SkillGapRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        profile = StudentProfile.objects.filter(user=request.user).first()
        if profile is None:
            raise NotFound("Create your student profile before checking skill gaps.")
        job = get_public_jobs().filter(pk=serializer.validated_data["job_id"]).first()
        if job is None:
            raise NotFound("Job not found.")
        result = compare_profile_to_job(profile, job)
        return Response(JobMatchSerializer(result).data)


class AIEndpoint(APIView):
    permission_classes = (IsAuthenticated, IsStudent)
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "ai_guidance"
    input_serializer_class = None

    def post(self, request):
        if len(request.body) > settings.AI_MAX_INPUT_CHARS * 5:
            return Response({"detail": "Request is too large."}, status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)
        serializer = self.input_serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            result = self.perform_ai(request, serializer.validated_data)
        except AIInputTooLarge:
            return Response({"detail": "The supplied content is too large."}, status=status.HTTP_400_BAD_REQUEST)
        except InvalidResumeError:
            return Response({"detail": "The selected resume could not be read."}, status=status.HTTP_400_BAD_REQUEST)
        except AIServiceError as error:
            return Response({"detail": error.public_message}, status=error.status_code)
        return Response(result)

    def profile(self, user):
        return StudentProfile.objects.filter(user=user).first()

    def resume_text(self, user, resume_id):
        resume = get_owned_resume(user, resume_id)
        if resume is None:
            return None
        return extract_resume_text(resume)


class ResumeAnalysisView(AIEndpoint):
    input_serializer_class = ResumeRequestSerializer

    def perform_ai(self, request, data):
        text = self.resume_text(request.user, data["resume_id"])
        if text is None:
            raise NotFound("Resume not found.")
        return analyze_resume(text, self.profile(request.user), data.get("target_role", ""))


class CareerGuidanceView(AIEndpoint):
    input_serializer_class = CareerRequestSerializer

    def perform_ai(self, request, data):
        return career_guidance(self.profile(request.user), data.get("question", ""))


class LearningRoadmapView(AIEndpoint):
    input_serializer_class = RoadmapRequestSerializer

    def perform_ai(self, request, data):
        job = None
        if data.get("job_id"):
            job = get_public_job(data["job_id"])
            if job is None:
                raise NotFound("Job not found.")
        return learning_roadmap(
            self.profile(request.user), data["target_role"], data["timeframe_weeks"],
            data["hours_per_week"], job,
        )


class ResumeImprovementView(AIEndpoint):
    input_serializer_class = ImprovementRequestSerializer

    def perform_ai(self, request, data):
        text = self.resume_text(request.user, data["resume_id"])
        if text is None:
            raise NotFound("Resume not found.")
        return resume_improvements(
            text, self.profile(request.user), data.get("target_role", ""), data.get("focus_areas", [])
        )


class JobResumeComparisonView(AIEndpoint):
    input_serializer_class = ComparisonRequestSerializer

    def perform_ai(self, request, data):
        text = self.resume_text(request.user, data["resume_id"])
        if text is None:
            raise NotFound("Resume not found.")
        job = get_public_job(data["job_id"])
        if job is None:
            raise NotFound("Job not found.")
        return compare_resume_job(text, self.profile(request.user), job)
