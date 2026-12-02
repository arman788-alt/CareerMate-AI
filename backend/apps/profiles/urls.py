from django.urls import path

from apps.profiles.views import (
    EducationDetailView,
    EducationListCreateView,
    ProfileSkillDetailView,
    ProfileSkillListCreateView,
    ProjectDetailView,
    ProjectListCreateView,
    ResumeDetailView,
    ResumeDownloadView,
    ResumeListCreateView,
    StudentProfileView,
    WorkExperienceDetailView,
    WorkExperienceListCreateView,
)

app_name = "profiles"

urlpatterns = [
    path("profile/", StudentProfileView.as_view(), name="student-profile"),
    path("skills/", ProfileSkillListCreateView.as_view(), name="skill-list"),
    path("skills/<int:pk>/", ProfileSkillDetailView.as_view(), name="skill-detail"),
    path("education/", EducationListCreateView.as_view(), name="education-list"),
    path("education/<int:pk>/", EducationDetailView.as_view(), name="education-detail"),
    path("experience/", WorkExperienceListCreateView.as_view(), name="experience-list"),
    path("experience/<int:pk>/", WorkExperienceDetailView.as_view(), name="experience-detail"),
    path("projects/", ProjectListCreateView.as_view(), name="project-list"),
    path("projects/<int:pk>/", ProjectDetailView.as_view(), name="project-detail"),
    path("resumes/", ResumeListCreateView.as_view(), name="resume-list"),
    path("resumes/<int:pk>/", ResumeDetailView.as_view(), name="resume-detail"),
    path(
        "resumes/<int:pk>/download/",
        ResumeDownloadView.as_view(),
        name="resume-download",
    ),
]
