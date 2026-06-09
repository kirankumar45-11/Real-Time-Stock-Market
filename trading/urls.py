from django.urls import path
from django.http import JsonResponse
from . import views

def list_supported_tickers(request):
    """
    HTTP Endpoint to query supported stock assets in our simulator.
    """
    supported_stocks = [
        {"symbol": "AAPL", "name": "Apple Inc."},
        {"symbol": "MSFT", "name": "Microsoft Corporation"},
        {"symbol": "GOOGL", "name": "Alphabet Inc."},
        {"symbol": "AMZN", "name": "Amazon.com Inc."},
        {"symbol": "TSLA", "name": "Tesla Inc."},
        {"symbol": "NVDA", "name": "NVIDIA Corporation"},
    ]
    return JsonResponse({
        "status": "success",
        "assets": supported_stocks
    })

urlpatterns = [
    # Dashboard HTML page
    path('', views.index_dashboard, name='dashboard'),
    
    # Supported asset listing API
    path('tickers/', list_supported_tickers, name='list-tickers'),
]
