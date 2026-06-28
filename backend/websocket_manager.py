"""WebSocket connection manager for real-time updates."""
from fastapi import WebSocket
from typing import Dict, Set
import logging

logger = logging.getLogger(__name__)


class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, Set[WebSocket]] = {
            "bookings": set(),
            "products": set()
        }
    
    async def connect(self, websocket: WebSocket, channel: str = "bookings"):
        await websocket.accept()
        if channel not in self.active_connections:
            self.active_connections[channel] = set()
        self.active_connections[channel].add(websocket)
        logger.info(f"WebSocket connected to {channel}. Total: {len(self.active_connections[channel])}")
    
    def disconnect(self, websocket: WebSocket, channel: str = "bookings"):
        if channel in self.active_connections:
            self.active_connections[channel].discard(websocket)
            logger.info(f"WebSocket disconnected from {channel}. Total: {len(self.active_connections[channel])}")
    
    async def broadcast(self, message: dict, channel: str = "bookings"):
        if channel in self.active_connections:
            dead_connections = set()
            for connection in self.active_connections[channel]:
                try:
                    await connection.send_json(message)
                except Exception as e:
                    logger.error(f"WebSocket send error: {e}")
                    dead_connections.add(connection)
            for conn in dead_connections:
                self.active_connections[channel].discard(conn)


# Singleton instance
ws_manager = ConnectionManager()


async def broadcast_booking_update(action: str, booking: dict):
    """Broadcast booking update to all connected WebSocket clients."""
    await ws_manager.broadcast({
        "type": "booking_update",
        "action": action,
        "booking": {
            "id": booking.get("id"),
            "status": booking.get("status"),
            "date": booking.get("date"),
            "time_slot": booking.get("time_slot")
        }
    })
