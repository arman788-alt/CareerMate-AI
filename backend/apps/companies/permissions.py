from rest_framework.permissions import BasePermission

from apps.companies.models import CompanyMembership


class IsCompanyMember(BasePermission):
    """Allow active members to read a company; only recruiters can edit it."""

    def has_object_permission(self, request, view, obj):
        membership = CompanyMembership.objects.filter(
            company=obj,
            user=request.user,
            is_active=True,
        ).first()
        if membership is None:
            return False
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return True
        return membership.role in (
            CompanyMembership.Role.OWNER,
            CompanyMembership.Role.RECRUITER,
        )
