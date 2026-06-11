"""
ASGI entry point — the "front door" for BOTH protocols.

  http  ──▶ normal Django views (pages, forms, auth)
  ws    ──▶ Django Channels consumers (chat + WebRTC signaling)

AuthMiddlewareStack gives every WebSocket access to the logged-in user
(scope["user"]) using the same session cookie as the rest of the site.
"""
import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "abistream.settings")

# Initialise Django BEFORE importing anything that touches models.
django_asgi_app = get_asgi_application()

from channels.auth import AuthMiddlewareStack            # noqa: E402
from channels.routing import ProtocolTypeRouter, URLRouter  # noqa: E402
from channels.security.websocket import AllowedHostsOriginValidator  # noqa: E402

import chat.routing      # noqa: E402
import streams.routing   # noqa: E402

application = ProtocolTypeRouter(
    {
        "http": django_asgi_app,
        "websocket": AllowedHostsOriginValidator(
            AuthMiddlewareStack(
                URLRouter(
                    chat.routing.websocket_urlpatterns
                    + streams.routing.websocket_urlpatterns
                )
            )
        ),
    }
)
