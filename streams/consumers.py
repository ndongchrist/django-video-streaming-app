"""
streams.consumers — WebRTC SIGNALING over WebSocket (/ws/signal/<id>/).

The video itself never touches Django: it flows browser-to-browser via
WebRTC. Django only relays the small "handshake" messages that let the
broadcaster and each viewer find each other:

  Viewer                 Django (this consumer)            Broadcaster
    │ viewer-join ───────────▶ broadcast to group ────────────▶ │
    │                                                           │ creates
    │ ◀──────────── offer (sent ONLY to this viewer) ◀───────── │ RTCPeerConnection
    │ answer ────────▶ relayed ONLY to broadcaster ───────────▶ │
    │ ◀──────────────── ice-candidates (both ways) ───────────▶ │
    │ ◀═══════════════ direct WebRTC video stream ═════════════ │

Targeted delivery works because every socket has a unique channel_name;
messages carrying a "target" are sent to that channel only.
"""
import json

from channels.generic.websocket import AsyncWebsocketConsumer


class SignalConsumer(AsyncWebsocketConsumer): 
    async def connect(self):
        self.stream_id = self.scope["url_route"]["kwargs"]["stream_id"]
        self.group = f"signal_{self.stream_id}"
        await self.channel_layer.group_add(self.group, self.channel_name)
        await self.accept()
        # Tell the client its own address so peers can reply to it directly.
        await self.send(json.dumps({"type": "welcome", "channel": self.channel_name}))

    async def disconnect(self, code):
        # Let the broadcaster clean up the peer connection of a leaving viewer.
        await self.channel_layer.group_send(
            self.group, {"type": "signal.message",
                         "payload": {"type": "peer-left", "sender": self.channel_name}})
        await self.channel_layer.group_discard(self.group, self.channel_name)

    async def receive(self, text_data):
        payload = json.loads(text_data)
        payload["sender"] = self.channel_name  # so the receiver can reply 1-to-1

        target = payload.pop("target", None)
        message = {"type": "signal.message", "payload": payload}

        if target:  # offer / answer / ICE → exactly one peer
            await self.channel_layer.send(target, message)
        else:       # viewer-join / broadcaster-live / stream-ended → everyone
            await self.channel_layer.group_send(self.group, message)

    async def signal_message(self, event):
        payload = event["payload"]
        if payload.get("sender") == self.channel_name:
            return  # don't echo a client's message back to itself
        await self.send(json.dumps(payload))
