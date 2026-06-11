"""
accounts.models — who is using the platform.

We keep Django's built-in User for authentication and attach a Profile
for everything presentational (display name, bio, avatar colour).
"""
from django.contrib.auth.models import User
from django.db import models


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    display_name = models.CharField(max_length=50, blank=True)
    bio = models.TextField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    AVATAR_COLORS = ["#FF4757", "#FFA502", "#2ED573", "#1E90FF", "#A55EEA", "#FF6B81"]

    @property
    def name(self) -> str:
        """What we show everywhere in the UI."""
        return self.display_name or self.user.username

    @property
    def avatar_color(self) -> str:
        """Deterministic colour per user — pure CSS avatars, no image uploads."""
        return self.AVATAR_COLORS[self.user.id % len(self.AVATAR_COLORS)]

    @property
    def initial(self) -> str:
        return self.name[:1].upper()

    def __str__(self):
        return f"Profile<{self.user.username}>"
