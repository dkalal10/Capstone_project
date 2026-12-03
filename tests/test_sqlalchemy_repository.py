"""Tests for SQLite persistence and transaction behavior."""
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.db import database
from app.db.database import Base
from app.db.models import AlertRow, DeviceRow
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)


@pytest.fixture
def session_factory(tmp_path):
    """Create an isolated SQLite database for each test."""
    engine = create_engine(f"sqlite:///{tmp_path / 'test-netpulse.db'}")
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    yield factory
    engine.dispose()


def test_create_read_update_summary_and_persistence(session_factory):
    with session_factory() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        created = service.register(
            "RTR-101", "Branch Router", "router", "192.168.10.1"
        )
        session.commit()
        assert service.get_device(created.device_id).name == "Branch Router"

        service.register("SW-102", "Floor Switch", "switch", "192.168.10.2")
        service.update_status("RTR-101", "offline")
        session.commit()
        assert service.get_device_summary().model_dump() == {
            "total_devices": 2,
            "online_count": 1,
            "offline_count": 1,
            "device_types": ["router", "switch"],
        }

    with session_factory() as new_session:
        repository = SQLAlchemyDeviceRepository(new_session)
        assert repository.get_device("RTR-101").status == "offline"
        assert len(repository.list_devices()) == 2
        assert len(repository.list_alerts()) == 1


def test_duplicate_and_missing_device_errors(session_factory):
    with session_factory() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        service.register("RTR-101", "Router", "router", "192.168.10.1")
        session.commit()

        with pytest.raises(DeviceAlreadyExistsError):
            service.register("RTR-101", "Duplicate", "router", "192.168.10.2")
        with pytest.raises(DeviceNotFoundError):
            service.get_device("missing")
        with pytest.raises(DeviceNotFoundError):
            service.update_status("missing", "offline")


def test_only_first_online_to_offline_change_creates_alert(session_factory):
    with session_factory() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        service.register("RTR-101", "Router", "router", "192.168.10.1")
        service.update_status("RTR-101", "offline")
        service.update_status("RTR-101", "offline")
        session.commit()

        alerts = service.repository.list_alerts()
        assert len(alerts) == 1
        assert alerts[0].device_id == "RTR-101"
        assert "online to offline" in alerts[0].message


def test_failed_unit_of_work_rolls_back_status_and_alert(
    session_factory, monkeypatch
):
    with session_factory() as session:
        SQLAlchemyDeviceRepository(session).add_device(
            "RTR-101", "Router", "router", "192.168.10.1", "online"
        )
        session.commit()

    monkeypatch.setattr(database, "SessionLocal", session_factory)
    transaction = database.get_session()
    session = next(transaction)
    service = DeviceService(SQLAlchemyDeviceRepository(session))
    service.update_status("RTR-101", "offline")

    with pytest.raises(RuntimeError, match="injected failure"):
        transaction.throw(RuntimeError("injected failure"))

    with session_factory() as verification_session:
        device = verification_session.scalar(
            select(DeviceRow).where(DeviceRow.device_id == "RTR-101")
        )
        alerts = verification_session.scalars(select(AlertRow)).all()
        assert device.status == "online"
        assert alerts == []
