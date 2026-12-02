from django.urls import path

from apps.administration.views import (
    AdminCompanyListView,
    AdminCompanyStatusView,
    AdminAnalyticsSummaryView,
    AdminAuditEventListView,
    AdminJobListView,
    AdminJobStatusView,
    AdminUserDetailView,
    AdminUserListView,
)

app_name = "administration"

urlpatterns = [
    path("analytics/summary/", AdminAnalyticsSummaryView.as_view(), name="admin-analytics-summary"),
    path("audit-events/", AdminAuditEventListView.as_view(), name="admin-audit-event-list"),
    path("users/", AdminUserListView.as_view(), name="admin-user-list"),
    path("users/<int:pk>/", AdminUserDetailView.as_view(), name="admin-user-detail"),
    path("companies/", AdminCompanyListView.as_view(), name="admin-company-list"),
    path("companies/<int:pk>/status/", AdminCompanyStatusView.as_view(), name="admin-company-status"),
    path("jobs/", AdminJobListView.as_view(), name="admin-job-list"),
    path("jobs/<int:pk>/status/", AdminJobStatusView.as_view(), name="admin-job-status"),
]
