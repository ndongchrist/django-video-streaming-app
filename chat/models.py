"""chat.models — every message is persisted so late joiners see history."""
from django.conf import settings
from django.db import models


class ChatMessage(models.Model):
    stream = models.ForeignKey("streams.Stream", on_delete=models.CASCADE,
                               related_name="messages")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name="chat_messages")
    content = models.CharField(max_length=300)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.user.username}: {self.content[:40]}"
