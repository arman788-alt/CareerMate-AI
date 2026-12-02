from django.contrib import admin

from apps.jobs.models import Job, JobSkill


class JobSkillInline(admin.TabularInline):
    model = JobSkill
    extra = 0
    autocomplete_fields = ("skill",)


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ("title", "company", "employment_type", "status", "created_at")
    list_filter = ("status", "employment_type", "work_mode", "experience_level")
    search_fields = ("title", "company__name", "location")
    readonly_fields = ("published_at", "created_at", "updated_at")
    autocomplete_fields = ("company", "created_by")
    inlines = (JobSkillInline,)


@admin.register(JobSkill)
class JobSkillAdmin(admin.ModelAdmin):
    list_display = ("job", "skill", "requirement_type")
    list_filter = ("requirement_type",)
    search_fields = ("job__title", "skill__name")
    autocomplete_fields = ("job", "skill")
