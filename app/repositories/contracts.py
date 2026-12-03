"""Contracts for device and alert storage."""
from datetime import datetime
from typing import Protocol

from app.models import AlertResponse, DeviceResponse


class DeviceRepository(Protocol):
    """Storage operations used by device services and alerts."""

    def add_device(self, device_id: str, name: str, device_type: str,
                   ip_address: str, status: str) -> DeviceResponse: ...

    def list_devices(self) -> list[DeviceResponse]: ...

    def get_device(self, device_id: str) -> DeviceResponse | None: ...

    def update_status(self, device_id: str, status: str) -> DeviceResponse: ...

    def save_alert(self, device_id: str, message: str, timestamp: datetime) -> AlertResponse: ...

    def list_alerts(self) -> list[AlertResponse]: ...
