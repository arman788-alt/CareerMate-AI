"""Explainable, local job matching based on a candidate profile."""

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from apps.jobs.models import JobSkill


PROFICIENCY_WEIGHT = {
    "beginner": 0.5,
    "intermediate": 0.7,
    "advanced": 0.9,
    "expert": 1.0,
}


def _clean(value):
    return " ".join(str(value or "").split())


def profile_text(profile):
    """Build local matching text from profile fields without reading resumes."""
    values = [profile.headline, profile.summary, profile.location]
    values.extend(profile.skills.values_list("name", flat=True))
    values.extend(profile.education_history.values_list("qualification", flat=True))
    values.extend(profile.education_history.values_list("field_of_study", flat=True))
    values.extend(profile.education_history.values_list("university__name", flat=True))
    values.extend(profile.work_experiences.values_list("job_title", flat=True))
    values.extend(profile.work_experiences.values_list("description", flat=True))
    values.extend(profile.projects.values_list("title", flat=True))
    values.extend(profile.projects.values_list("description", flat=True))
    values.extend(profile.career_interests.values_list("name", flat=True))
    return _clean(" ".join(_clean(value) for value in values))


def job_text(job):
    values = [
        job.title,
        job.description,
        job.education_requirements,
        job.experience_requirements,
        job.location,
    ]
    values.extend(entry.skill.name for entry in job.job_skills.all())
    return _clean(" ".join(_clean(value) for value in values))


def _skill_scores(profile, job):
    candidate_skills = {
        row.skill.name.casefold(): PROFICIENCY_WEIGHT.get(row.proficiency, 0.5)
        for row in profile.profile_skills.select_related("skill")
    }
    job_skills = list(job.job_skills.select_related("skill"))
    required = [
        row.skill.name
        for row in job_skills
        if row.requirement_type == JobSkill.RequirementType.REQUIRED
    ]
    preferred = [
        row.skill.name
        for row in job_skills
        if row.requirement_type == JobSkill.RequirementType.PREFERRED
    ]

    def matched(names):
        return [name for name in names if name.casefold() in candidate_skills]

    def coverage(names):
        if not names:
            return 0.0
        return sum(candidate_skills.get(name.casefold(), 0.0) for name in names) / len(names)

    required_coverage = coverage(required)
    preferred_coverage = coverage(preferred)
    skills_score = (
        required_coverage if not preferred
        else required_coverage * 0.85 + preferred_coverage * 0.15
    )
    return {
        "required": required,
        "preferred": preferred,
        "matched_required": matched(required),
        "missing_required": [name for name in required if name.casefold() not in candidate_skills],
        "matched_preferred": matched(preferred),
        "required_score": round(required_coverage * 100),
        "preferred_score": round(preferred_coverage * 100),
        "skills_score": skills_score,
    }


def rank_jobs_for_profile(profile, jobs):
    """Return score details for each job, ranked by a 75/25 skill/text score."""
    jobs = list(jobs)
    if not jobs:
        return []

    candidate = profile_text(profile)
    documents = [candidate or "candidate"] + [job_text(job) or "job" for job in jobs]
    try:
        matrix = TfidfVectorizer(
            stop_words="english", ngram_range=(1, 2), max_features=4000
        ).fit_transform(documents)
        similarities = cosine_similarity(matrix[0:1], matrix[1:]).ravel()
    except ValueError:
        similarities = [0.0] * len(jobs)

    results = []
    for job, similarity in zip(jobs, similarities):
        skill = _skill_scores(profile, job)
        text_score = float(similarity)
        total = skill["skills_score"] * 0.75 + text_score * 0.25
        results.append({
            "job": job,
            "match_score": round(total * 100),
            "matched_required_skills": skill["matched_required"],
            "missing_required_skills": skill["missing_required"],
            "matched_preferred_skills": skill["matched_preferred"],
            "score_factors": {
                "required_skill_match": skill["required_score"],
                "preferred_skill_match": skill["preferred_score"],
                "text_similarity": round(text_score * 100),
            },
            "_similarity": text_score,
        })
    results.sort(key=lambda item: (item["match_score"], item["_similarity"]), reverse=True)
    for result in results:
        result.pop("_similarity")
    return results


def compare_profile_to_job(profile, job):
    """Return one local skill-gap comparison and explainable score factors."""
    return rank_jobs_for_profile(profile, [job])[0]
