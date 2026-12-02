from django.urls import path

from apps.jobs.views import (
    CloseJobView,
    CompanyJobCreateView,
    JobDetailView,
    JobListView,
    PublishJobView,
    RecruiterJobDetailView,
    RecruiterJobListView,
)

app_name = "jobs"

urlpatterns = [
    path("jobs/", JobListView.as_view(), name="job-list"),
    path("jobs/<int:pk>/", JobDetailView.as_view(), name="job-detail"),
    path(
        "companies/<int:company_id>/jobs/",
        CompanyJobCreateView.as_view(),
        name="company-job-create",
    ),
    path("recruiter/jobs/", RecruiterJobListView.as_view(), name="recruiter-job-list"),
    path(
        "recruiter/jobs/<int:pk>/",
        RecruiterJobDetailView.as_view(),
        name="recruiter-job-detail",
    ),
    path(
        "recruiter/jobs/<int:pk>/publish/",
        PublishJobView.as_view(),
        name="job-publish",
    ),
    path(
        "recruiter/jobs/<int:pk>/close/",
        CloseJobView.as_view(),
        name="job-close",
    ),
]
