from apps.profiles.models import Skill, normalize_name


def get_or_create_skill(name):
    """Return the shared skill record for a normalized skill name."""

    normalized_name = normalize_name(name)
    skill = Skill.objects.filter(name__iexact=normalized_name).first()
    if skill:
        return skill
    return Skill.objects.create(name=normalized_name)
