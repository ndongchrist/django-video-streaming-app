"""
streams.models — a Stream is one broadcast session.

Lifecycle:  CREATED ──(streamer clicks Go Live)──▶ LIVE ──(End stream)──▶ ENDED
"""
import uuid

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone


class Stream(models.Model):
    class Status(models.TextChoices):
        CREATED = "created", "Created"
        LIVE = "live", "Live"
        ENDED = "ended", "Ended"

    class Category(models.TextChoices):
        TALK = "talk", "Talk show"
        MUSIC = "music", "Music"
        GAMING = "gaming", "Gaming"
        EDUCATION = "education", "Education"
        SPORT = "sport", "Sport"
        OTHER = "other", "Other"

    # UUID primary key → unguessable URLs like /watch/9f3a.../
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    streamer = models.ForeignKey(settings.AUTH_USER_MODEL,
                                 on_delete=models.CASCADE, related_name="streams")
    title = models.CharField(max_length=120)
    description = models.TextField(max_length=500, blank=True)
    category = models.CharField(max_length=20, choices=Category.choices,
                                default=Category.OTHER)
    status = models.CharField(max_length=10, choices=Status.choices,
                              default=Status.CREATED)
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    peak_viewers = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-created_at"]

    # ── lifecycle helpers (views/consumers call these, never set fields raw) ──
    def go_live(self):
        self.status = self.Status.LIVE
        self.started_at = timezone.now()
        self.save(update_fields=["status", "started_at"])

    def end(self):
        self.status = self.Status.ENDED
        self.ended_at = timezone.now()
        self.save(update_fields=["status", "ended_at"])

    def record_viewers(self, count: int):
        if count > self.peak_viewers:
            self.peak_viewers = count
            self.save(update_fields=["peak_viewers"])

    @property
    def is_live(self):
        return self.status == self.Status.LIVE

    @property
    def duration(self):
        if self.started_at:
            end = self.ended_at or timezone.now()
            return end - self.started_at
        return None

    def get_absolute_url(self):
        return reverse("streams:watch", args=[self.id])

    def __str__(self):
        return f"{self.title} ({self.get_status_display()})"
