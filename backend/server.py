"""
Aquaworld Nature Gallery - Backend API Server (V2 Modular Architecture)

This is the main FastAPI application that combines all modular routers.
All route logic has been extracted into separate router modules for maintainability.

Router Structure:
- auth_router: Login, profile, address, role management
- booking_router: Bookings, availability, slots, customer dashboard
- order_router: Product orders, V2 unified orders, combined orders, payments
- shop_router: Shops, role requests, notifications
- product_router: Products, categories, inventory
- config_router: Business config, app settings, social links, UPI
- review_router: Reviews
- chat_router: AI chat
- stats_router: Admin statistics, exports
- gallery_router: Photo gallery
- service_router: Services, extra charges
- amc_router: AMC (Annual Maintenance Contract)
- upload_router: File uploads
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from starlette.middleware.cors import CORSMiddleware
from database import db, client, run_startup
from websocket_manager import ws_manager
import os
import logging

# Import all routers
from routers.auth_router import router as auth_router
from routers.auth_pin_router import router as auth_pin_router  # PIN authentication (MongoDB)
from routers.booking_router import router as booking_router
from routers.order_router import router as order_router
from routers.shop_router import router as shop_router
from routers.product_router import router as product_router
from routers.config_router import router as config_router
from routers.review_router import router as review_router
from routers.chat_router import router as chat_router
from routers.stats_router import router as stats_router
from routers.gallery_router import router as gallery_router
from routers.service_router import router as service_router
from routers.amc_router import router as amc_router
from routers.upload_router import router as upload_router
from routers.work_item_router import router as work_item_router
from routers.tank_notes_router import router as tank_notes_router
from routers.staff_router import router as staff_router
from routers.attendance_router import router as attendance_router
from routers.shop_config_router import router as shop_config_router
from routers.business_router import router as business_router
from routers.staff_invitation_router import router as staff_invitation_router
from routers.workforce_router import router as workforce_router

# Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Create the main app
app = FastAPI(
    title="Aquaworld Nature Gallery API",
    description="Backend API for aquarium service business",
    version="2.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_credentials=False,
    allow_origins=os.environ['CORS_ORIGINS'].split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include all routers with /api prefix
app.include_router(auth_router, prefix="/api")
app.include_router(booking_router, prefix="/api")
app.include_router(order_router, prefix="/api")
app.include_router(shop_router, prefix="/api")
app.include_router(product_router, prefix="/api")
app.include_router(config_router, prefix="/api")
app.include_router(review_router, prefix="/api")
app.include_router(chat_router, prefix="/api")
app.include_router(stats_router, prefix="/api")
app.include_router(gallery_router, prefix="/api")
app.include_router(service_router, prefix="/api")
app.include_router(amc_router, prefix="/api")
app.include_router(upload_router, prefix="/api")
app.include_router(work_item_router, prefix="/api")
app.include_router(tank_notes_router, prefix="/api")
app.include_router(staff_router, prefix="/api")
app.include_router(attendance_router, prefix="/api")
app.include_router(shop_config_router, prefix="/api")
app.include_router(business_router, prefix="/api")
app.include_router(staff_invitation_router, prefix="/api")
app.include_router(workforce_router, prefix="/api")
app.include_router(auth_pin_router)  # PIN auth endpoints under /api/auth


# ============== WEBSOCKET ENDPOINTS ==============
@app.websocket("/ws/bookings")
async def websocket_bookings(websocket: WebSocket):
    """WebSocket endpoint for real-time booking updates."""
    await ws_manager.connect(websocket, "bookings")
    try:
        while True:
            # Keep connection alive, receive messages but don't process them
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, "bookings")


# ============== HEALTH CHECK ==============
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "version": "2.0.0"}


@app.get("/api/health")
async def api_health_check():
    """API health check endpoint."""
    return {"status": "healthy", "version": "2.0.0"}


# ============== STARTUP & SHUTDOWN ==============
@app.on_event("startup")
async def startup_tasks():
    """Run startup migrations and initializations."""
    await run_startup()
    logger.info("Server startup completed - V2 Modular Architecture")


@app.on_event("shutdown")
async def shutdown_db_client():
    """Close database connection on shutdown."""
    client.close()
    logger.info("Server shutdown - database connection closed")
