import json
import logging
from channels.generic.websocket import AsyncJsonWebsocketConsumer

logger = logging.getLogger(__name__)

class StockConsumer(AsyncJsonWebsocketConsumer):
    """
    High-performance production-ready asynchronous WebSocket consumer for trading/market updates.
    Handles dynamic connection streams, symbol-specific subscriptions, 
    and handles downstream price updates via Redis Channel Layers.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.subscribed_groups = set()
        self.symbol = None

    async def connect(self):
        """
        Invoked when the client initializes a WebSocket connection.
        Supports dynamic connection parameters both from URL path routes
        and in-socket frame subscriptions.
        """
        # Retrieve dynamic symbol from URL pattern if present
        self.symbol = self.scope.get('url_route', {}).get('kwargs', {}).get('symbol')

        # Accept the connection request
        await self.accept()
        logger.info(f"WebSocket client connected. Scope: {self.channel_name}")

        if self.symbol:
            # Format group/ticker name uniformly (e.g. ticker_AAPL)
            self.symbol = self.symbol.upper().strip()
            group_name = f"ticker_{self.symbol}"

            # Join the dynamic channel layer group
            await self.channel_layer.group_add(group_name, self.channel_name)
            self.subscribed_groups.add(group_name)
            
            logger.info(f"Client joined static group {group_name} on connection.")
            await self.send_json({
                "status": "connected",
                "message": f"Successfully subscribed to symbol: {self.symbol}",
                "symbol": self.symbol
            })
        else:
            # Let the client connect and send custom subscribe frames
            await self.send_json({
                "status": "connected",
                "message": "Connected successfully. Send an action: 'subscribe' with a symbol to start streaming ticks."
            })

    async def disconnect(self, close_code):
        """
        Invoked when the socket is closed. Ensures clean garbage collection
        and discards active channel layers to prevent resource leaks.
        """
        # Gracefully discard from all subscribed channel groups
        for group_name in list(self.subscribed_groups):
            await self.channel_layer.group_discard(group_name, self.channel_name)
            logger.debug(f"Discarded subscription to channel layer: {group_name}")
        
        self.subscribed_groups.clear()
        logger.info(f"WebSocket client disconnected gracefully. Code: {close_code}")

    async def receive(self, text_data=None, bytes_data=None):
        """
        Overrides the raw receive handler to catch malformed JSON payloads
        and protect the event loop.
        """
        if text_data is not None:
            try:
                content = json.loads(text_data)
            except json.JSONDecodeError as e:
                logger.warning(f"Malformed WS payload received: {text_data}. Error: {e}")
                await self.send_json({
                    "status": "error",
                    "message": "Malformed JSON payload. Please verify structure."
                })
                return

            await self.receive_json(content)

    async def receive_json(self, content, **kwargs):
        """
        Core router for message payloads sent from client.
        Supports dynamic actions: 'subscribe' and 'unsubscribe'.
        """
        action = content.get("action")
        symbol = content.get("symbol")

        if not action:
            await self.send_json({
                "status": "error",
                "message": "Required 'action' key missing in payload."
            })
            return

        if action == "subscribe":
            if not symbol:
                await self.send_json({
                    "status": "error",
                    "message": "Required 'symbol' parameter missing for subscription."
                })
                return

            symbol = symbol.upper().strip()
            group_name = f"ticker_{symbol}"

            if group_name not in self.subscribed_groups:
                await self.channel_layer.group_add(group_name, self.channel_name)
                self.subscribed_groups.add(group_name)
                logger.info(f"Channel {self.channel_name} subscribed to {group_name}")
                await self.send_json({
                    "status": "success",
                    "message": f"Successfully subscribed to {symbol}",
                    "symbol": symbol
                })
            else:
                await self.send_json({
                    "status": "info",
                    "message": f"Already subscribed to {symbol}",
                    "symbol": symbol
                })

        elif action == "unsubscribe":
            if not symbol:
                await self.send_json({
                    "status": "error",
                    "message": "Required 'symbol' parameter missing for unsubscribe."
                })
                return

            symbol = symbol.upper().strip()
            group_name = f"ticker_{symbol}"

            if group_name in self.subscribed_groups:
                await self.channel_layer.group_discard(group_name, self.channel_name)
                self.subscribed_groups.remove(group_name)
                logger.info(f"Channel {self.channel_name} unsubscribed from {group_name}")
                await self.send_json({
                    "status": "success",
                    "message": f"Successfully unsubscribed from {symbol}",
                    "symbol": symbol
                })
            else:
                await self.send_json({
                    "status": "error",
                    "message": f"Not actively subscribed to {symbol}",
                    "symbol": symbol
                })

        else:
            await self.send_json({
                "status": "error",
                "message": f"Unsupported dynamic action: {action}"
            })

    async def price_update(self, event):
        """
        Receives stock tick events dispatched from Redis channel groups,
        and broadcasts them down to the WebSocket client immediately.
        """
        # Event payload comes from the custom streamer or celery workers.
        try:
            await self.send_json({
                "type": "price_update",
                "symbol": event.get("symbol"),
                "price": event.get("price"),
                "change": event.get("change"),
                "change_percent": event.get("change_percent"),
                "timestamp": event.get("timestamp")
            })
        except Exception as e:
            logger.error(f"Failed to forward market tick downstream: {e}")
            # Do not raise to keep socket connection stable
streamer_active = True
