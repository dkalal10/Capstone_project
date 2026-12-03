"""In-memory repository for device and alert storage."""
from typing import Dict, List, Optional
from app.models import DeviceResponse, AlertResponse
from copy import deepcopy
from datetime import datetime


class InMemoryDeviceRepository:
    """Repository for managing devices and alerts in memory."""

    def __init__(self):
        """Initialize in-memory storage."""
        self.devices: Dict[str, dict] = {}
        self.alerts: List[dict] = []

    def add_device(self, device_id: str, name: str, device_type: str,
                   ip_address: str, status: str) -> DeviceResponse:
        """Add a new device to storage."""
        device = {
            "device_id": device_id,
            "name": name,
            "device_type": device_type,
            "ip_address": ip_address,
            "status": status
        }
        self.devices[device_id] = device
        return DeviceResponse(**device)

    def list_devices(self) -> List[DeviceResponse]:
        """Return all devices."""
        return [DeviceResponse(**deepcopy(device)) for device in self.devices.values()]

    def get_device(self, device_id: str) -> Optional[DeviceResponse]:
        """Get a device by ID; return None if not found."""
        if device_id in self.devices:
            return DeviceResponse(**deepcopy(self.devices[device_id]))
        return None

    def update_status(self, device_id: str, status: str) -> DeviceResponse:
        """Update device status and return updated device."""
        if device_id in self.devices:
            self.devices[device_id]["status"] = status
            return DeviceResponse(**deepcopy(self.devices[device_id]))
        return None

    def save_alert(self, device_id: str, message: str, timestamp: datetime) -> AlertResponse:
        """Save an alert."""
        alert = {
            "device_id": device_id,
            "message": message,
            "timestamp": timestamp
        }
        self.alerts.append(alert)
        return AlertResponse(**alert)

    def list_alerts(self) -> List[AlertResponse]:
        """Return all alerts."""
        return [AlertResponse(**deepcopy(alert)) for alert in self.alerts]
