from django.contrib import admin
from django.urls import path, include
from django.http import JsonResponse
from trading.views import index_dashboard

def health_check(request):
    """
    Standard HTTP health check endpoint for deployment monitoring.
    """
    return JsonResponse({
        "status": "healthy",
        "service": "FinTech Stock Market Suite API",
        "asgi_server": "Daphne/Channels"
    })

urlpatterns = [
    # Absolute root page serves the live stock market terminal
    path('', index_dashboard, name='root-dashboard'),
    
    path('admin/', admin.site.urls),
    path('health/', health_check, name='health-check'),
    path('api/trading/', include('trading.urls')),
]
