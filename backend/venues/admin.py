from django.contrib import admin

from .models import SearchJob, Shortlist, ShortlistSummary, Venue


@admin.register(Venue)
class VenueAdmin(admin.ModelAdmin):
    list_display = ("name", "city", "capacity", "price_per_day", "created_at")
    list_filter = ("city", "created_at")
    search_fields = ("name", "city", "description")


@admin.register(Shortlist)
class ShortlistAdmin(admin.ModelAdmin):
    list_display = ("user", "venue", "created_at")
    list_filter = ("created_at",)
    search_fields = ("user__username", "venue__name", "venue__city")


@admin.register(SearchJob)
class SearchJobAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "status", "created_at", "updated_at")
    list_filter = ("status", "created_at")
    search_fields = ("id", "query", "user__username")
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(ShortlistSummary)
class ShortlistSummaryAdmin(admin.ModelAdmin):
    list_display = ("user", "created_at")
    search_fields = ("user__username",)
