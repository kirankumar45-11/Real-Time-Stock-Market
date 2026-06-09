from django.urls import re_path
from . import consumers

# Dynamic patterns allowing clients to subscribe via URL segments or straight WS connections
websocket_urlpatterns = [
    # Match ws/trading/stocks/AAPL/ dynamically
    re_path(r'^ws/trading/stocks/(?P<symbol>\w+)/$', consumers.StockConsumer.as_asgi()),
    
    # Match ws/trading/stocks/ for broad client-directed subscriptions
    re_path(r'^ws/trading/stocks/$', consumers.StockConsumer.as_asgi()),
]
