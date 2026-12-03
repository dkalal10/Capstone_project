"""Demonstrate SQLite CRUD using a disposable temporary database."""
from tempfile import TemporaryDirectory

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.db.database import Base
from app.db.models import DeviceRow


def main() -> None:
    with TemporaryDirectory(prefix="netpulse-crud-") as directory:
        engine = create_engine(f"sqlite:///{directory}/crud-demo.db")
        Base.metadata.create_all(bind=engine)
        SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

        with SessionLocal() as session:
            session.add(
                DeviceRow(
                    device_id="DEMO-101",
                    name="Demo Router",
                    device_type="router",
                    ip_address="192.168.10.101",
                    status="online",
                )
            )
            session.commit()
        print("Create: added DEMO-101.")

        with SessionLocal() as session:
            device = session.scalar(
                select(DeviceRow).where(DeviceRow.device_id == "DEMO-101")
            )
            print(f"Read: found {device.device_id} with status {device.status}.")
            device.status = "offline"
            session.commit()
        print("Update: changed DEMO-101 to offline.")

        with SessionLocal() as session:
            device = session.get(DeviceRow, "DEMO-101")
            session.delete(device)
            session.commit()
            remaining = session.scalar(
                select(DeviceRow).where(DeviceRow.device_id == "DEMO-101")
            )
        print(f"Delete: removed DEMO-101; remaining record is {remaining}.")
        engine.dispose()


if __name__ == "__main__":
    main()
