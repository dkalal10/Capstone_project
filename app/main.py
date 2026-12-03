"""FastAPI application entry point."""
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError, DeviceService
from app.routes.devices import create_device_router

# Create application
app = FastAPI(
    title="NetPulse",
    description="Network device monitoring API",
    version="1.0.0"
)


@app.exception_handler(DeviceAlreadyExistsError)
async def device_already_exists_handler(request: Request, exc: DeviceAlreadyExistsError) -> JSONResponse:
    return JSONResponse(status_code=409, content={"detail": "Device already exists"})


@app.exception_handler(DeviceNotFoundError)
async def device_not_found_handler(request: Request, exc: DeviceNotFoundError) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": "Device not found"})


# Initialize repository and service
repository = InMemoryDeviceRepository()
service = DeviceService(repository)

# Include routes
router = create_device_router(service)
app.include_router(router)
