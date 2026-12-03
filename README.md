# NetPulse

NetPulse is a Python and FastAPI learning project for registering network devices,
tracking their status, and recording offline-transition alerts. A SQLAlchemy
repository stores devices and alerts in the local SQLite database `netpulse.db`,
so records persist across server restarts. No database server or real network
devices are required.

## Setup and run

Requires Python 3.11 or newer.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open [Swagger UI](http://127.0.0.1:8000/docs) to try the API.

```bash
python -m pytest -q
python -m examples.async_probe_demo
python -m examples.sqlite_crud_demo
```

The demo compares three simulated probes run sequentially and concurrently.
Each probe waits for 0.2 seconds; it does not contact a device, change a status,
or create an alert.

The SQLite CRUD example uses a temporary database and demonstrates Create,
Read, Update, and Delete without changing the app database or adding a public
DELETE endpoint.

## Python runtime and persistence

Uvicorn is the ASGI server that runs the FastAPI ASGI application. ASGI supports
async endpoints such as the simulated probe; its synchronous device lookup is
offloaded to a worker thread. The other SQLAlchemy-backed routes are synchronous
`def` handlers, so FastAPI runs their database work outside the async event loop.
This differs from the older synchronous WSGI interface, which is not designed
for async request handling.

Each request uses one SQLAlchemy session. Successful requests commit once, and
exceptions roll back the transaction; an online-to-offline status change and
its alert are saved together. The local database is created on application
startup and is ignored by Git.

## API endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| POST | `/devices` | Register a device |
| GET | `/devices` | List devices |
| GET | `/devices/summary` | Count statuses and list unique sorted types |
| GET | `/devices/{device_id}` | Retrieve a device |
| GET | `/devices/{device_id}/probe` | Run a simulated async probe |
| PATCH | `/devices/{device_id}/status` | Update status |
| GET | `/alerts` | List offline-transition alerts |
| GET | `/health` | Check application health |

Duplicate IDs return 409, unknown devices return 404, and invalid input returns
422. An alert is created only when a device changes from online to offline;
repeating an offline update does not create another alert.

## Day-wise progress and images

### Day 1: API fundamentals

Built the original six endpoints, device validation, in-memory storage, and
offline-transition alert rule. The following existing images are illustrations
of the Day 1 API and architecture.

![Day 1 endpoint overview illustration](day1-swagger-ui.png)

<details>
<summary>More Day 1 illustrations</summary>

![Day 1 API example illustration](day1-api-example.png)
![Day 1 architecture illustration](day1-architecture.png)

</details>

### Day 2: Python backend fundamentals

Added a repository protocol, device summary, centralized domain error handlers,
an asynchronous simulated probe, a concurrency demo, and focused tests.

**Swagger UI with the new summary and probe endpoints:**

![Day 2 Swagger endpoints](day2-swagger-ui.png)

The following captures show a router and switch, one offline transition alert,
the device summary, and a simulated probe. The repeated offline update was
performed before capturing the alert response.

<details>
<summary>Show Day 2 Swagger results</summary>

![Two registered devices](day2-devices.png)
![Device summary](day2-summary.png)
![One offline transition alert](day2-alert.png)
![Simulated device probe](day2-probe.png)

</details>

## Project layout

```text
app/
  main.py                       FastAPI app and exception handlers
  db/                           SQLite engine, session dependency, and ORM models
  models.py                     Request and response models
  events.py                     Offline alert creation
  repositories/                 Repository protocol and storage implementations
  dependencies.py               Per-request service and repository wiring
  routes/                       HTTP endpoints
  services/                     Device business logic and simulated probe
examples/async_probe_demo.py    Sequential and concurrent probe demonstration
examples/sqlite_crud_demo.py    CRUD example using a temporary SQLite database
tests/                          Isolated service and SQLite persistence tests
requirements.txt                Python dependencies
```

See [ARCHITECTURE.md](ARCHITECTURE.md) for the original Day 1 design notes.
