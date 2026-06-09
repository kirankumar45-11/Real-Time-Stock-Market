import asyncio
import random
import logging
from datetime import datetime, timezone
from django.core.management.base import BaseCommand
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync

logger = logging.getLogger(__name__)

# Mock stock tickers and their seed prices
INITIAL_SECURITIES = {
    "AAPL": 175.50,
    "MSFT": 415.20,
    "GOOGL": 150.80,
    "AMZN": 178.40,
    "TSLA": 170.20,
    "NVDA": 875.00,
}

class Command(BaseCommand):
    help = "Asynchronous mock market worker that streams simulated real-time stock ticks to the Redis Channel Layer."

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS("Starting Real-Time Mock Stock Streamer..."))
        self.stdout.write(self.style.WARNING("Logs will report ticks broadcast to channel layer groups. Press Ctrl+C to terminate."))
        
        channel_layer = get_channel_layer()
        if channel_layer is None:
            self.stdout.write(self.style.ERROR("Error: Channel Layer is not configured. Verify Redis backend settings."))
            return

        prices = INITIAL_SECURITIES.copy()

        try:
            # Execute the asynchronous event loop inside Django command thread context
            async_to_sync(self.stream_ticks)(channel_layer, prices)
        except KeyboardInterrupt:
            self.stdout.write(self.style.SUCCESS("\nMock Stock Streamer gracefully terminated by user."))

    async def stream_ticks(self, channel_layer, prices):
        """
        Runs an infinite async loop that updates mock asset values 
        and publishes them to their respective channel layer groups.
        """
        while True:
            for symbol, current_price in prices.items():
                # Simulates realistic high-frequency market shifts between -1.5% and +1.5%
                pct_shift = random.uniform(-0.015, 0.015)
                change = current_price * pct_shift
                new_price = round(current_price + change, 2)
                prices[symbol] = new_price

                # Build out-of-band JSON payload compatible with consumer expected handlers
                payload = {
                    "type": "price_update",
                    "symbol": symbol,
                    "price": new_price,
                    "change": round(change, 2),
                    "change_percent": round(pct_shift * 100, 2),
                    "timestamp": datetime.now(timezone.utc).isoformat()
                }

                # Construct symbol-specific channel group name
                group_name = f"ticker_{symbol}"

                # Broadcast raw event to all consumers subscribed to ticker group
                await channel_layer.group_send(group_name, payload)
                logger.debug(f"Broadcasted tick: {symbol} -> ${new_price} ({payload['change_percent']}%)")

            # High-frequency streaming speed (1 second updates)
            await asyncio.sleep(1.0)
