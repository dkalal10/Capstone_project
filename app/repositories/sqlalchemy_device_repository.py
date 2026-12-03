"""SQLAlchemy-backed implementation of the device repository contract."""
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow
from app.models import AlertResponse, DeviceResponse


class SQLAlchemyDeviceRepository:
    """Store devices and alerts using the request's SQLAlchemy session."""

    def __init__(self, session: Session):
        self.session = session

    def add_device(
        self,
        device_id: str,
        name: str,
        device_type: str,
        ip_address: str,
        status: str,
    ) -> DeviceResponse:
        row = DeviceRow(
            device_id=device_id,
            name=name,
            device_type=device_type,
            ip_address=ip_address,
            status=status,
        )
        self.session.add(row)
        return self._device_response(row)

    def list_devices(self) -> list[DeviceResponse]:
        rows = self.session.scalars(select(DeviceRow)).all()
        return [self._device_response(row) for row in rows]

    def get_device(self, device_id: str) -> DeviceResponse | None:
        row = self.session.scalar(
            select(DeviceRow).where(DeviceRow.device_id == device_id)
        )
        return self._device_response(row) if row is not None else None

    def update_status(self, device_id: str, status: str) -> DeviceResponse:
        row = self.session.scalar(
            select(DeviceRow).where(DeviceRow.device_id == device_id)
        )
        if row is None:
            raise LookupError(f"Device {device_id} not found")
        row.status = status
        return self._device_response(row)

    def save_alert(
        self, device_id: str, message: str, timestamp: datetime
    ) -> AlertResponse:
        row = AlertRow(device_id=device_id, message=message, timestamp=timestamp)
        self.session.add(row)
        return self._alert_response(row)

    def list_alerts(self) -> list[AlertResponse]:
        rows = self.session.scalars(select(AlertRow)).all()
        return [self._alert_response(row) for row in rows]

    @staticmethod
    def _device_response(row: DeviceRow) -> DeviceResponse:
        return DeviceResponse(
            device_id=row.device_id,
            name=row.name,
            device_type=row.device_type,
            ip_address=row.ip_address,
            status=row.status,
        )

    @staticmethod
    def _alert_response(row: AlertRow) -> AlertResponse:
        timestamp = row.timestamp
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)
        return AlertResponse(
            device_id=row.device_id,
            message=row.message,
            timestamp=timestamp,
        )
