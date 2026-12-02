from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.permissions import IsRecruiter
from apps.companies.models import Company, CompanyMembership
from apps.companies.permissions import IsCompanyMember
from apps.companies.serializers import (
    CompanyCreateSerializer,
    CompanyMemberCreateSerializer,
    CompanyMemberSerializer,
    CompanyMemberUpdateSerializer,
    CompanySerializer,
)
from apps.companies.services import (
    add_company_member,
    remove_company_member,
    update_company_member,
)


class CompanyListCreateView(generics.ListCreateAPIView):
    permission_classes = (IsAuthenticated, IsRecruiter)

    def get_queryset(self):
        return Company.objects.filter(
            memberships__user=self.request.user,
            memberships__is_active=True,
        ).distinct()

    def get_serializer_class(self):
        if self.request.method == "POST":
            return CompanyCreateSerializer
        return CompanySerializer

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class CompanyDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = CompanySerializer
    permission_classes = (IsAuthenticated, IsRecruiter, IsCompanyMember)

    def get_queryset(self):
        return Company.objects.filter(
            memberships__user=self.request.user,
            memberships__is_active=True,
        ).distinct()


class CompanyOwnerQueryMixin:
    """Scope team management to companies where the user is an active owner."""

    permission_classes = (IsAuthenticated, IsRecruiter)

    def get_company(self):
        return get_object_or_404(
            Company.objects.filter(
                memberships__user=self.request.user,
                memberships__is_active=True,
                memberships__role=CompanyMembership.Role.OWNER,
            ).distinct(),
            pk=self.kwargs["company_id"],
        )


class CompanyMemberListCreateView(
    CompanyOwnerQueryMixin,
    generics.ListCreateAPIView,
):
    serializer_class = CompanyMemberSerializer

    def get_queryset(self):
        return (
            CompanyMembership.objects.filter(company=self.get_company())
            .select_related("user")
            .order_by("user__full_name", "pk")
        )

    def create(self, request, *args, **kwargs):
        company = self.get_company()
        input_serializer = CompanyMemberCreateSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        membership = add_company_member(
            company,
            email=input_serializer.validated_data["email"],
            role=input_serializer.validated_data["role"],
        )
        return Response(
            CompanyMemberSerializer(membership).data,
            status=status.HTTP_201_CREATED,
        )


class CompanyMemberDetailView(CompanyOwnerQueryMixin, generics.GenericAPIView):
    serializer_class = CompanyMemberSerializer

    def get_membership(self):
        return get_object_or_404(
            CompanyMembership.objects.select_related("user"),
            company=self.get_company(),
            pk=self.kwargs["member_id"],
        )

    def get(self, request, *args, **kwargs):
        return Response(CompanyMemberSerializer(self.get_membership()).data)

    def patch(self, request, *args, **kwargs):
        membership = self.get_membership()
        input_serializer = CompanyMemberUpdateSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        membership = update_company_member(
            membership,
            **input_serializer.validated_data,
        )
        return Response(CompanyMemberSerializer(membership).data)

    def delete(self, request, *args, **kwargs):
        remove_company_member(self.get_membership())
        return Response(status=status.HTTP_204_NO_CONTENT)
