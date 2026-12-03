"""Device routes and endpoints."""
from fastapi import APIRouter
from app.models import DeviceCreate, DeviceResponse, DeviceSummary, StatusUpdate, AlertResponse
from app.services.device_service import DeviceService
from app.services.probe import simulate_device_probe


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
        return service.register(
            device.device_id,
            device.name,
            device.device_type,
            device.ip_address,
            device.status
        )

    @router.get("/devices", response_model=list[DeviceResponse])
    def list_devices() -> list[DeviceResponse]:
        """List all registered devices."""
        return service.list_devices()

    @router.get("/devices/summary", response_model=DeviceSummary)
    def device_summary() -> DeviceSummary:
        """Summarize registered devices."""
        return service.get_device_summary()

    @router.get(
        "/devices/{device_id}",
        response_model=DeviceResponse,
        responses={404: {"description": "Device not found"}},
    )
    def get_device(device_id: str) -> DeviceResponse:
        """Get a device by ID. Returns HTTP 404 if device not found."""
        return service.get_device(device_id)

    @router.get(
        "/devices/{device_id}/probe",
        responses={404: {"description": "Device not found"}},
    )
    async def probe_device(device_id: str) -> dict[str, str | bool]:
        """Simulate a probe without changing device state."""
        service.get_device(device_id)
        return await simulate_device_probe(device_id)

    @router.patch(
        "/devices/{device_id}/status",
        response_model=DeviceResponse,
        responses={404: {"description": "Device not found"}},
    )
    def update_device_status(device_id: str, status_update: StatusUpdate) -> DeviceResponse:
        """Update device status. Returns HTTP 404 if device not found. HTTP 200 on success."""
        return service.update_status(device_id, status_update.status)

    @router.get("/alerts", response_model=list[AlertResponse])
    def get_alerts() -> list[AlertResponse]:
        """Get all recorded offline transition alerts."""
        return service.repository.list_alerts()

    @router.get("/health")
    def health() -> dict:
        """Health check endpoint. Returns HTTP 200 with status ok."""
        return {"status": "ok"}

    return router
