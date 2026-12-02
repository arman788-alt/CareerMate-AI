from pathlib import Path

from django.http import FileResponse
from django.shortcuts import get_object_or_404
from rest_framework import filters, generics, status
from rest_framework.exceptions import NotFound
from rest_framework.pagination import PageNumberPagination
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.accounts.permissions import IsStudent
from apps.profiles.models import (
    Education,
    ProfileSkill,
    Project,
    Resume,
    Skill,
    StudentProfile,
    WorkExperience,
)
from apps.profiles.serializers import (
    EducationSerializer,
    ProfileSkillSerializer,
    ProjectSerializer,
    ResumeSerializer,
    SkillSerializer,
    StudentProfileSerializer,
    WorkExperienceSerializer,
)


class SkillCataloguePagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100


class UploadScopedRateThrottle(ScopedRateThrottle):
    """Apply an upload quota only to POST requests, not resume listing."""

    def allow_request(self, request, view):
        if request.method != "POST":
            return True
        return super().allow_request(request, view)


class SkillCatalogueView(generics.ListAPIView):
    """Public, read-only list of normalized skill names for search and autocomplete."""

    serializer_class = SkillSerializer
    permission_classes = (AllowAny,)
    pagination_class = SkillCataloguePagination
    filter_backends = (filters.SearchFilter, filters.OrderingFilter)
    search_fields = ("name",)
    ordering_fields = ("name",)
    ordering = ("name",)

    def get_queryset(self):
        return Skill.objects.all()


class StudentProfileView(APIView):
    permission_classes = (IsStudent,)

    def get_profile(self, user):
        try:
            return user.student_profile
        except StudentProfile.DoesNotExist as error:
            raise NotFound("Create your student profile first.") from error

    def get(self, request):
        profile = self.get_profile(request.user)
        serializer = StudentProfileSerializer(profile, context={"request": request})
        return Response(serializer.data)

    def post(self, request):
        if StudentProfile.objects.filter(user=request.user).exists():
            return Response(
                {"detail": "A student profile already exists."},
                status=status.HTTP_409_CONFLICT,
            )

        serializer = StudentProfileSerializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        profile = serializer.save(user=request.user)
        return Response(
            StudentProfileSerializer(profile, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )

    def put(self, request):
        return self.update_profile(request, partial=False)

    def patch(self, request):
        return self.update_profile(request, partial=True)

    def update_profile(self, request, partial):
        profile = self.get_profile(request.user)
        serializer = StudentProfileSerializer(
            profile,
            data=request.data,
            partial=partial,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        profile = serializer.save()
        return Response(
            StudentProfileSerializer(profile, context={"request": request}).data
        )


class OwnedProfileQuerysetMixin:
    permission_classes = (IsStudent,)

    def get_profile(self):
        try:
            return self.request.user.student_profile
        except StudentProfile.DoesNotExist as error:
            raise NotFound("Create your student profile first.") from error


class ProfileSkillListCreateView(
    OwnedProfileQuerysetMixin,
    generics.ListCreateAPIView,
):
    serializer_class = ProfileSkillSerializer

    def get_queryset(self):
        return self.get_profile().profile_skills.select_related("skill")

    def perform_create(self, serializer):
        serializer.save(profile=self.get_profile())


class ProfileSkillDetailView(
    OwnedProfileQuerysetMixin,
    generics.RetrieveUpdateDestroyAPIView,
):
    serializer_class = ProfileSkillSerializer

    def get_queryset(self):
        return self.get_profile().profile_skills.select_related("skill")


class EducationListCreateView(
    OwnedProfileQuerysetMixin,
    generics.ListCreateAPIView,
):
    serializer_class = EducationSerializer

    def get_queryset(self):
        return self.get_profile().education_history.select_related(
            "university",
            "department",
        )

    def perform_create(self, serializer):
        serializer.save(profile=self.get_profile())


class EducationDetailView(
    OwnedProfileQuerysetMixin,
    generics.RetrieveUpdateDestroyAPIView,
):
    serializer_class = EducationSerializer

    def get_queryset(self):
        return self.get_profile().education_history.select_related(
            "university",
            "department",
        )


class WorkExperienceListCreateView(
    OwnedProfileQuerysetMixin,
    generics.ListCreateAPIView,
):
    serializer_class = WorkExperienceSerializer

    def get_queryset(self):
        return self.get_profile().work_experiences.all()

    def perform_create(self, serializer):
        serializer.save(profile=self.get_profile())


class WorkExperienceDetailView(
    OwnedProfileQuerysetMixin,
    generics.RetrieveUpdateDestroyAPIView,
):
    serializer_class = WorkExperienceSerializer

    def get_queryset(self):
        return self.get_profile().work_experiences.all()


class ProjectListCreateView(
    OwnedProfileQuerysetMixin,
    generics.ListCreateAPIView,
):
    serializer_class = ProjectSerializer

    def get_queryset(self):
        return self.get_profile().projects.prefetch_related("skills")

    def perform_create(self, serializer):
        serializer.save(profile=self.get_profile())


class ProjectDetailView(
    OwnedProfileQuerysetMixin,
    generics.RetrieveUpdateDestroyAPIView,
):
    serializer_class = ProjectSerializer

    def get_queryset(self):
        return self.get_profile().projects.prefetch_related("skills")


class ResumeListCreateView(
    OwnedProfileQuerysetMixin,
    generics.ListCreateAPIView,
):
    serializer_class = ResumeSerializer
    parser_classes = (MultiPartParser, FormParser, JSONParser)
    throttle_classes = (UploadScopedRateThrottle,)
    throttle_scope = "resume_upload"

    def get_queryset(self):
        return self.get_profile().resumes.all()

    def perform_create(self, serializer):
        serializer.save(profile=self.get_profile())


class ResumeDetailView(
    OwnedProfileQuerysetMixin,
    generics.RetrieveDestroyAPIView,
):
    serializer_class = ResumeSerializer

    def get_queryset(self):
        return self.get_profile().resumes.all()


class ResumeDownloadView(APIView):
    permission_classes = (IsStudent,)

    def get(self, request, pk):
        resume = get_object_or_404(
            Resume,
            pk=pk,
            profile__user=request.user,
        )
        try:
            resume.file.open("rb")
        except OSError as error:
            raise NotFound("The resume file is unavailable.") from error

        response = FileResponse(
            resume.file,
            as_attachment=True,
            filename=Path(resume.original_filename).name,
            content_type="application/pdf",
        )
        response["Cache-Control"] = "private, no-store"
        response["X-Content-Type-Options"] = "nosniff"
        return response
