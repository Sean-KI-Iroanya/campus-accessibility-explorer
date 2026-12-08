from django.contrib import admin
from .models import AccessibilityIssueReport, Facility, CampusArea, CampusPath
from django.contrib.gis.admin import GISModelAdmin


@admin.register(Facility)
class FacilityAdmin(GISModelAdmin):
    list_display = ('name', 'category', 'location')
    list_filter = ('category',)
    search_fields = ('name', 'description')

@admin.register(CampusArea)
class CampusAreaAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name', 'description')

@admin.register(CampusPath)
class CampusPathAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name', 'description')

@admin.register(AccessibilityIssueReport)
class AccessibilityIssueReportAdmin(admin.ModelAdmin):
    list_display = ("facility", "issue_type", "reported_at", "reviewed")
    list_filter = ("reviewed", "issue_type")
    search_fields = ("facility__name", "note")
    readonly_fields = ("facility", "issue_type", "note", "reported_at")
    ordering = ("-reported_at", "-pk")