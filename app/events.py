"""Event handlers for device status changes."""
from datetime import datetime, timezone
from app.repositories.device_repository import InMemoryDeviceRepository


def create_offline_alert(repository: InMemoryDeviceRepository, device_id: str) -> None:
    """
    Create an alert when a device transitions from online to offline.
    
    Records the alert with a clear message and UTC timestamp.
    """
    message = f"Device {device_id} has transitioned from online to offline"
    timestamp = datetime.now(timezone.utc)
    repository.save_alert(device_id, message, timestamp)
