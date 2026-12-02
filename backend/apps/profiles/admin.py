from django.contrib import admin

from apps.profiles.models import CareerInterest, Department, Skill, University


@admin.register(University)
class UniversityAdmin(admin.ModelAdmin):
    search_fields = ("name",)
    ordering = ("name",)


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("name", "university")
    list_filter = ("university",)
    search_fields = ("name", "university__name")
    autocomplete_fields = ("university",)


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    search_fields = ("name",)
    ordering = ("name",)


@admin.register(CareerInterest)
class CareerInterestAdmin(admin.ModelAdmin):
    search_fields = ("name",)
    ordering = ("name",)
