"""Device models with validation."""
from pydantic import BaseModel, field_validator, IPvAnyAddress
from typing import Literal
from datetime import datetime


class DeviceCreate(BaseModel):
    """Model for creating a new device."""
    device_id: str
    name: str
    device_type: Literal["router", "switch", "server"]
    ip_address: str
    status: Literal["online", "offline"] = "online"

    @field_validator("ip_address")
    @classmethod
    def validate_ipv4(cls, v: str) -> str:
        """Validate that ip_address is a valid IPv4 address."""
        try:
            IPvAnyAddress(v)
            return v
        except ValueError:
            raise ValueError("ip_address must be a valid IPv4 address")

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "device_id": "RTR-101",
                    "name": "Branch Router",
                    "device_type": "router",
                    "ip_address": "192.168.10.1",
                    "status": "online"
                }
            ]
        }
    }


class DeviceResponse(BaseModel):
    """Model for device response."""
    device_id: str
    name: str
    device_type: Literal["router", "switch", "server"]
    ip_address: str
    status: Literal["online", "offline"]


class DeviceSummary(BaseModel):
    """Summary of registered devices."""
    total_devices: int
    online_count: int
    offline_count: int
    device_types: list[str]


class StatusUpdate(BaseModel):
    """Model for updating device status."""
    status: Literal["online", "offline"]

    model_config = {
        "json_schema_extra": {
            "examples": [
                {"status": "offline"},
                {"status": "online"}
            ]
        }
    }


class AlertResponse(BaseModel):
    """Model for alert response."""
    device_id: str
    message: str
    timestamp: datetime

