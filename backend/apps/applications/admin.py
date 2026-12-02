from django.contrib import admin

from apps.applications.models import ApplicationStatusHistory, JobApplication


@admin.register(JobApplication)
class JobApplicationAdmin(admin.ModelAdmin):
    list_display = ("id", "job", "candidate_name", "status", "submitted_at")
    list_filter = ("status", "submitted_at")
    search_fields = ("job__title", "candidate__user__full_name")
    readonly_fields = ("submitted_at", "updated_at")
    # Candidate profiles and private resume records are intentionally not
    # registered as standalone admin models.
    autocomplete_fields = ("job",)

    @admin.display(description="Candidate", ordering="candidate__user__full_name")
    def candidate_name(self, obj):
        return obj.candidate.user.full_name


@admin.register(ApplicationStatusHistory)
class ApplicationStatusHistoryAdmin(admin.ModelAdmin):
    list_display = ("application", "from_status", "to_status", "changed_by", "changed_at")
    list_filter = ("to_status", "changed_at")
    search_fields = ("application__job__title", "changed_by__email")
    readonly_fields = ("application", "from_status", "to_status", "changed_by", "changed_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
