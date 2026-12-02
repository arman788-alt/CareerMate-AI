from django.urls import path

from apps.applications.views import (
    ApplyForJobView,
    CandidateApplicationDetailView,
    CandidateApplicationListView,
    RecruiterApplicationDetailView,
    RecruiterApplicationResumeView,
    RecruiterApplicationStatusView,
    RecruiterJobApplicationsView,
    WithdrawApplicationView,
)

app_name = "applications"

urlpatterns = [
    path(
        "jobs/<int:job_id>/applications/",
        ApplyForJobView.as_view(),
        name="apply-for-job",
    ),
    path(
        "candidate/applications/",
        CandidateApplicationListView.as_view(),
        name="candidate-application-list",
    ),
    path(
        "candidate/applications/<int:pk>/",
        CandidateApplicationDetailView.as_view(),
        name="candidate-application-detail",
    ),
    path(
        "candidate/applications/<int:pk>/withdraw/",
        WithdrawApplicationView.as_view(),
        name="candidate-application-withdraw",
    ),
    path(
        "recruiter/jobs/<int:job_id>/applications/",
        RecruiterJobApplicationsView.as_view(),
        name="recruiter-job-applications",
    ),
    path(
        "recruiter/applications/<int:pk>/",
        RecruiterApplicationDetailView.as_view(),
        name="recruiter-application-detail",
    ),
    path(
        "recruiter/applications/<int:pk>/status/",
        RecruiterApplicationStatusView.as_view(),
        name="recruiter-application-status",
    ),
    path(
        "recruiter/applications/<int:pk>/resume/",
        RecruiterApplicationResumeView.as_view(),
        name="recruiter-application-resume",
    ),
]
