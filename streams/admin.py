from django.contrib import admin

from .models import Stream


@admin.register(Stream)
class StreamAdmin(admin.ModelAdmin):
    list_display = ("title", "streamer", "status", "peak_viewers", "created_at")
    list_filter = ("status", "category")
