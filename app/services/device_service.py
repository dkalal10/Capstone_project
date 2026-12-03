"""Business logic for device management."""
from app.repositories.contracts import DeviceRepository
from app.models import DeviceResponse, DeviceSummary
from app.events import create_offline_alert


class DeviceAlreadyExistsError(Exception):
    """Raised when attempting to register a device with duplicate ID."""
    pass


class DeviceNotFoundError(Exception):
    """Raised when a device is not found."""
    pass


class DeviceService:
    """Service for managing devices and business rules."""

    def __init__(self, repository: DeviceRepository):
        """Initialize service with a repository."""
        self.repository = repository

    def register(self, device_id: str, name: str, device_type: str,
                 ip_address: str, status: str = "online") -> DeviceResponse:
        """Register a new device; raise DeviceAlreadyExistsError if ID exists."""
        if self.repository.get_device(device_id) is not None:
            raise DeviceAlreadyExistsError(f"Device {device_id} already exists")
        return self.repository.add_device(device_id, name, device_type, ip_address, status)

    def list_devices(self) -> list[DeviceResponse]:
        """List all registered devices."""
        return self.repository.list_devices()

    def get_device_summary(self) -> DeviceSummary:
        """Summarize device statuses and distinct device types."""
        devices = self.repository.list_devices()
        return DeviceSummary(
            total_devices=len(devices),
            online_count=sum(device.status == "online" for device in devices),
            offline_count=sum(device.status == "offline" for device in devices),
            device_types=sorted({device.device_type for device in devices}),
        )

    def get_device(self, device_id: str) -> DeviceResponse:
        """Get a device by ID; raise DeviceNotFoundError if not found."""
        device = self.repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(f"Device {device_id} not found")
        return device

    def update_status(self, device_id: str, new_status: str) -> DeviceResponse:
        """Update device status; check for online-to-offline transition and trigger alert."""
        device = self.repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(f"Device {device_id} not found")

        # Check if transitioning from online to offline
        old_status = device.status
        if old_status == "online" and new_status == "offline":
            create_offline_alert(self.repository, device_id)

        return self.repository.update_status(device_id, new_status)
