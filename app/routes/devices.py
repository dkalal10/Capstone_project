"""Device routes and endpoints."""
from fastapi import APIRouter, HTTPException
from app.models import DeviceCreate, DeviceResponse, StatusUpdate, AlertResponse
from app.services.device_service import DeviceService, DeviceAlreadyExistsError, DeviceNotFoundError


def create_device_router(service: DeviceService) -> APIRouter:
    """Create and configure the device router."""
    router = APIRouter()

    @router.post(
        "/devices",
        status_code=201,
        response_model=DeviceResponse,
        responses={409: {"description": "Device already exists"}},
    )
    def register_device(device: DeviceCreate) -> DeviceResponse:
        """Register a new device. Returns HTTP 201 on success, 409 if device_id already exists."""
        try:
            return service.register(
                device.device_id,
                device.name,
                device.device_type,
                device.ip_address,
                device.status
            )
        except DeviceAlreadyExistsError:
            raise HTTPException(status_code=409, detail="Device already exists")

    @router.get("/devices", response_model=list[DeviceResponse])
    def list_devices() -> list[DeviceResponse]:
        """List all registered devices."""
        return service.list_devices()

    @router.get(
        "/devices/{device_id}",
        response_model=DeviceResponse,
        responses={404: {"description": "Device not found"}},
    )
    def get_device(device_id: str) -> DeviceResponse:
        """Get a device by ID. Returns HTTP 404 if device not found."""
        try:
            return service.get_device(device_id)
        except DeviceNotFoundError:
            raise HTTPException(status_code=404, detail="Device not found")

    @router.patch(
        "/devices/{device_id}/status",
        response_model=DeviceResponse,
        responses={404: {"description": "Device not found"}},
    )
    def update_device_status(device_id: str, status_update: StatusUpdate) -> DeviceResponse:
        """Update device status. Returns HTTP 404 if device not found. HTTP 200 on success."""
        try:
            return service.update_status(device_id, status_update.status)
        except DeviceNotFoundError:
            raise HTTPException(status_code=404, detail="Device not found")

    @router.get("/alerts", response_model=list[AlertResponse])
    def get_alerts() -> list[AlertResponse]:
        """Get all recorded offline transition alerts."""
        return service.repository.list_alerts()

    @router.get("/health")
    def health() -> dict:
        """Health check endpoint. Returns HTTP 200 with status ok."""
        return {"status": "ok"}

    return router
