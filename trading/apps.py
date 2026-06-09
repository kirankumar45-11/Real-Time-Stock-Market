import os
import threading
import logging
from django.apps import AppConfig

logger = logging.getLogger(__name__)

class TradingConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'trading'

    def ready(self):
        # Prevent double-execution when Django autoloader is active
        if os.environ.get('RUN_MAIN') == 'true':
            # Run the mock stock ticker generator as an in-process thread 
            # to feed the InMemoryChannelLayer (shared state in same process)
            thread = threading.Thread(target=self.start_in_process_streamer, daemon=True)
            thread.start()

    def start_in_process_streamer(self):
        import time
        import random
        from datetime import datetime, timezone
        from channels.layers import get_channel_layer
        from asgiref.sync import async_to_sync

        logger.info("Initializing in-process background stock tick streamer...")
        # Give Daphne server a moment to boot completely
        time.sleep(2.0)
        
        channel_layer = get_channel_layer()
        if not channel_layer:
            logger.warning("No channel layer is configured. In-process streamer stopped.")
            return

        prices = {
            "AAPL": 175.50,
            "MSFT": 415.20,
            "GOOGL": 150.80,
            "AMZN": 178.40,
            "TSLA": 170.20,
            "NVDA": 875.00,
        }

        while True:
            for symbol, current_price in list(prices.items()):
                pct_shift = random.uniform(-0.015, 0.015)
                change = current_price * pct_shift
                new_price = round(current_price + change, 2)
                prices[symbol] = new_price

                payload = {
                    "type": "price_update",
                    "symbol": symbol,
                    "price": new_price,
                    "change": round(change, 2),
                    "change_percent": round(pct_shift * 100, 2),
                    "timestamp": datetime.now(timezone.utc).isoformat()
                }

                group_name = f"ticker_{symbol}"
                try:
                    async_to_sync(channel_layer.group_send)(group_name, payload)
                except Exception as e:
                    logger.debug(f"Failed broadcasting in-process stock tick: {e}")

            time.sleep(1.0)
