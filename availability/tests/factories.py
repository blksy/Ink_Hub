"""Factories for creating availability test data."""

from artists.models import ProfessionalProfile
from studios.models import Studio, StudioMembership
from users.models import User


def create_membership(
    studio: Studio,
    email: str,
    role: str = StudioMembership.Role.EMPLOYEE,
    status: str = StudioMembership.Status.ACTIVE,
) -> StudioMembership:
    """Create a professional studio membership for testing."""

    user = User.objects.create_user(
        email=email,
        password="testpass123",
        role=User.Role.PROFESSIONAL,
    )

    professional = ProfessionalProfile.objects.create(
        user=user,
    )

    membership = StudioMembership.objects.create(
        studio=studio,
        professional=professional,
        role=role,
        status=status,
    )

    return membership
