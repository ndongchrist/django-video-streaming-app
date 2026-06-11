from django.urls import re_path

from . import consumers

websocket_urlpatterns = [
    re_path(r"^ws/signal/(?P<stream_id>[0-9a-f-]+)/$",
            consumers.SignalConsumer.as_asgi()),
]
