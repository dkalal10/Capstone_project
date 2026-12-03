"""Tests for DeviceService."""
import asyncio
import pytest
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import (
    DeviceService,
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
)
from app.services.probe import simulate_device_probe


@pytest.fixture
def repository():
    """Provide a fresh in-memory repository for each test."""
    return InMemoryDeviceRepository()


@pytest.fixture
def service(repository):
    """Provide a fresh DeviceService for each test."""
    return DeviceService(repository)


def test_register_device(service):
    """Test successfully registering a device."""
    result = service.register(
        device_id="RTR-101",
        name="Branch Router",
        device_type="router",
        ip_address="192.168.10.1",
        status="online",
    )
    assert result.device_id == "RTR-101"
    assert result.name == "Branch Router"
    assert result.status == "online"


def test_register_duplicate_device_raises_error(service):
    """Test that registering a device with duplicate ID raises DeviceAlreadyExistsError."""
    service.register(
        device_id="RTR-101",
        name="Branch Router",
        device_type="router",
        ip_address="192.168.10.1",
    )
    with pytest.raises(DeviceAlreadyExistsError):
        service.register(
            device_id="RTR-101",
            name="Another Router",
            device_type="router",
            ip_address="192.168.10.2",
        )


def test_get_nonexistent_device_raises_error(service):
    """Test that getting a non-existent device raises DeviceNotFoundError."""
    with pytest.raises(DeviceNotFoundError):
        service.get_device("NONEXISTENT")


def test_update_nonexistent_device_raises_error(service):
    """Test that updating a non-existent device raises DeviceNotFoundError."""
    with pytest.raises(DeviceNotFoundError):
        service.update_status("NONEXISTENT", "offline")


def test_initial_offline_registration_no_alert(service, repository):
    """Test that registering a device as initially offline does not create an alert."""
    service.register(
        device_id="RTR-102",
        name="Branch Router 2",
        device_type="router",
        ip_address="192.168.10.2",
        status="offline",
    )
    alerts = repository.list_alerts()
    assert len(alerts) == 0


def test_online_to_offline_transition_creates_alert(service, repository):
    """Test that transitioning from online to offline creates exactly one alert."""
    # Register device as online
    service.register(
        device_id="RTR-103",
        name="Branch Router 3",
        device_type="router",
        ip_address="192.168.10.3",
        status="online",
    )
    
    # Transition to offline
    service.update_status("RTR-103", "offline")
    
    alerts = repository.list_alerts()
    assert len(alerts) == 1
    assert alerts[0].device_id == "RTR-103"
    assert "offline" in alerts[0].message


def test_repeated_offline_updates_no_additional_alert(service, repository):
    """Test that repeated offline updates do not create additional alerts."""
    # Register device as online
    service.register(
        device_id="RTR-104",
        name="Branch Router 4",
        device_type="router",
        ip_address="192.168.10.4",
        status="online",
    )
    
    # Transition to offline (first time - should create alert)
    service.update_status("RTR-104", "offline")
    alerts_after_first = repository.list_alerts()
    assert len(alerts_after_first) == 1
    
    # Transition to offline again (should not create additional alert)
    service.update_status("RTR-104", "offline")
    alerts_after_second = repository.list_alerts()
    assert len(alerts_after_second) == 1


def test_offline_to_online_transition_no_alert(service, repository):
    """Test that transitioning from offline to online does not create an alert."""
    # Register device as offline
    service.register(
        device_id="RTR-105",
        name="Branch Router 5",
        device_type="router",
        ip_address="192.168.10.5",
        status="offline",
    )
    
    # Transition to online
    service.update_status("RTR-105", "online")
    
    alerts = repository.list_alerts()
    assert len(alerts) == 0


def test_list_devices(service):
    """Test listing all registered devices."""
    service.register(
        device_id="RTR-201",
        name="Router 1",
        device_type="router",
        ip_address="192.168.10.1",
    )
    service.register(
        device_id="SWC-201",
        name="Switch 1",
        device_type="switch",
        ip_address="192.168.10.2",
    )
    
    devices = service.list_devices()
    assert len(devices) == 2
    assert any(d.device_id == "RTR-201" for d in devices)
    assert any(d.device_id == "SWC-201" for d in devices)


def test_empty_device_summary(service):
    assert service.get_device_summary().model_dump() == {
        "total_devices": 0,
        "online_count": 0,
        "offline_count": 0,
        "device_types": [],
    }


def test_populated_device_summary(service):
    service.register("SW-1", "Switch", "switch", "192.168.10.1")
    service.register("RTR-1", "Router", "router", "192.168.10.2")
    service.register("SW-2", "Switch 2", "switch", "192.168.10.3")
    service.update_status("RTR-1", "offline")

    assert service.get_device_summary().model_dump() == {
        "total_devices": 3,
        "online_count": 2,
        "offline_count": 1,
        "device_types": ["router", "switch"],
    }


def test_simulated_device_probe():
    assert asyncio.run(simulate_device_probe("RTR-101")) == {
        "device_id": "RTR-101",
        "reachable": True,
        "simulated": True,
    }
