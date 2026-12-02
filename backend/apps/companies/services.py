"""Business rules for managing who can act for a company."""

from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.accounts.models import User
from apps.companies.models import CompanyMembership


def _other_active_owner_exists(membership):
    return CompanyMembership.objects.filter(
        company=membership.company,
        role=CompanyMembership.Role.OWNER,
        is_active=True,
    ).exclude(pk=membership.pk).exists()


@transaction.atomic
def add_company_member(company, email, role):
    """Add an existing active recruiter to a company by email.

    The API design allows an invitation flow later. This first version adds the
    recruiter directly so company collaboration works without an email provider.
    """

    user = User.objects.filter(
        email__iexact=email.strip(),
        role=User.Role.RECRUITER,
        is_active=True,
    ).first()
    if user is None:
        raise ValidationError(
            {"email": "No active recruiter account uses this email address."}
        )
    if CompanyMembership.objects.filter(company=company, user=user).exists():
        raise ValidationError(
            {"email": "This recruiter is already a member of the company."}
        )

    return CompanyMembership.objects.create(company=company, user=user, role=role)


@transaction.atomic
def update_company_member(membership, role=None, is_active=None):
    """Change a membership while keeping at least one active owner."""

    new_role = membership.role if role is None else role
    new_is_active = membership.is_active if is_active is None else is_active
    removes_active_owner = (
        membership.role == CompanyMembership.Role.OWNER
        and membership.is_active
        and (new_role != CompanyMembership.Role.OWNER or not new_is_active)
    )
    if removes_active_owner and not _other_active_owner_exists(membership):
        raise ValidationError("A company must keep at least one active owner.")

    membership.role = new_role
    membership.is_active = new_is_active
    membership.save(update_fields=("role", "is_active"))
    return membership


@transaction.atomic
def remove_company_member(membership):
    """Delete a membership unless it is the company's last active owner."""

    if (
        membership.role == CompanyMembership.Role.OWNER
        and membership.is_active
        and not _other_active_owner_exists(membership)
    ):
        raise ValidationError("A company must keep at least one active owner.")

    membership.delete()
