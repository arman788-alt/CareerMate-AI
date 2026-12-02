from django.urls import path

from apps.companies.views import (
    CompanyDetailView,
    CompanyListCreateView,
    CompanyMemberDetailView,
    CompanyMemberListCreateView,
)

app_name = "companies"

urlpatterns = [
    path("", CompanyListCreateView.as_view(), name="company-list"),
    path(
        "<int:company_id>/members/",
        CompanyMemberListCreateView.as_view(),
        name="company-member-list",
    ),
    path(
        "<int:company_id>/members/<int:member_id>/",
        CompanyMemberDetailView.as_view(),
        name="company-member-detail",
    ),
    path("<int:pk>/", CompanyDetailView.as_view(), name="company-detail"),
]
