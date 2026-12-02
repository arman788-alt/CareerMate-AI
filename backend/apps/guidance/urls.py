from django.urls import path

from apps.guidance.views import (
    CareerGuidanceView,
    JobResumeComparisonView,
    LearningRoadmapView,
    JobRecommendationsView,
    SkillGapView,
    ResumeAnalysisView,
    ResumeImprovementView,
)

app_name = "guidance"

urlpatterns = [
    path("recommendations/jobs/", JobRecommendationsView.as_view(), name="job-recommendations"),
    path("skill-gap/", SkillGapView.as_view(), name="skill-gap"),
    path("ai/resume-analysis/", ResumeAnalysisView.as_view(), name="resume-analysis"),
    path("career-recommendations/", CareerGuidanceView.as_view(), name="career-recommendations"),
    path("ai/learning-roadmap/", LearningRoadmapView.as_view(), name="learning-roadmap"),
    path("ai/resume-improvement/", ResumeImprovementView.as_view(), name="resume-improvement"),
    path("ai/job-resume-comparison/", JobResumeComparisonView.as_view(), name="job-resume-comparison"),
]
