"""
chat.consumers — real-time chat + live viewer counter (/ws/chat/<id>/).

One Channels GROUP per stream: chat_<stream_id>. Anyone (even anonymous)
may connect and read; only authenticated users may send. Each connection
also bumps a per-stream presence counter so everyone sees a live
viewer count, and the stream's peak_viewers stat is updated.
"""
import json

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer

# In-process presence counter — perfect for dev / single worker.
# In production with several workers, store this in Redis instead.
PRESENCE: dict[str, int] = {}


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        print(self.channel_layer, "------------------------------------------------------------------")
        self.stream_id = self.scope["url_route"]["kwargs"]["stream_id"]
        self.group = f"chat_{self.stream_id}"
        self.user = self.scope["user"]

        await self.channel_layer.group_add(self.group, self.channel_name)
        await self.accept()
        await self._update_presence(+1)

    async def disconnect(self, code):
        await self.channel_layer.group_discard(self.group, self.channel_name)
        await self._update_presence(-1)

    async def receive(self, text_data):
        if not self.user.is_authenticated:
            await self.send(json.dumps({"type": "error",
                                        "detail": "Sign in to join the chat."}))
            return

        content = json.loads(text_data).get("message", "").strip()[:300]
        if not content:
            return

        message = await self._save_message(content)
        await self.channel_layer.group_send(
            self.group, {"type": "chat.message", **message})

    # ── group event handlers (fan-out to every connected socket) ─────────
    async def chat_message(self, event):
        await self.send(json.dumps({k: v for k, v in event.items() if k != "type"}
                                   | {"type": "chat"}))

    async def presence_update(self, event):
        await self.send(json.dumps({"type": "presence", "count": event["count"]}))

    # ── helpers ───────────────────────────────────────────────────────────
    async def _update_presence(self, delta: int):
        count = max(0, PRESENCE.get(self.stream_id, 0) + delta)
        PRESENCE[self.stream_id] = count
        await self._record_peak(count)
        await self.channel_layer.group_send(
            self.group, {"type": "presence.update", "count": count})

    @database_sync_to_async
    def _save_message(self, content):
        from streams.models import Stream
        from .models import ChatMessage

        stream = Stream.objects.get(id=self.stream_id)
        msg = ChatMessage.objects.create(stream=stream, user=self.user,
                                         content=content)
        profile = self.user.profile
        return {
            "username": profile.name,
            "initial": profile.initial,
            "color": profile.avatar_color,
            "message": msg.content,
            "time": msg.created_at.strftime("%H:%M"),
            "is_streamer": stream.streamer_id == self.user.id,
        }

    @database_sync_to_async
    def _record_peak(self, count):
        from streams.models import Stream
        stream = Stream.objects.filter(id=self.stream_id).first()
        if stream:
            stream.record_viewers(count)
