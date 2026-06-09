from django.shortcuts import render

def index_dashboard(request):
    """
    Renders the premium real-time FinTech stock market terminal page.
    """
    return render(request, 'trading/dashboard.html')
