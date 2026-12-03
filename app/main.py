"""FastAPI application entry point."""
from fastapi import FastAPI
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import DeviceService
from app.routes.devices import create_device_router

# Create application
app = FastAPI(
    title="NetPulse",
    description="Network device monitoring API",
    version="1.0.0"
)

# Initialize repository and service
repository = InMemoryDeviceRepository()
service = DeviceService(repository)

# Include routes
router = create_device_router(service)
app.include_router(router)
