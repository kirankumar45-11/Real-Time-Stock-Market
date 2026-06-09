import os
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack

# Establish the default django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')

# Initialize Django ASGI application early to ensure the AppRegistry is fully loaded
# before we import routing, consumers, or channel layers.
django_asgi_app = get_asgi_application()

# Import the routing config after get_asgi_application() to prevent AppRegistryNotReady exceptions
import trading.routing

application = ProtocolTypeRouter({
    # Handle standard HTTP requests
    "http": django_asgi_app,
    
    # Handle WebSocket connections with default user authentication middleware
    "websocket": AuthMiddlewareStack(
        URLRouter(
            trading.routing.websocket_urlpatterns
        )
    ),
})
