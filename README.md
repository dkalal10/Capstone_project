# NetPulse: Network Monitoring Labs

NetPulse is a beginner-friendly, layered FastAPI application for registering
network devices, changing their status, and recording offline-transition
alerts. The three hands-on labs build on the **same application**, moving from
in-memory storage to a typed repository contract and finally to persistent
SQLite storage. Probes are simulated; this is not a real monitoring system.

| Lab | Focus | Storage at the end of that lab |
| --- | --- | --- |
| [Day 1 / Hands-on 1](#day-1--hands-on-1-network-monitoring-architecture) | Layered API, validation, alerts, tests | In memory; reset on restart |
| [Day 2 / Hands-on 2](#day-2--hands-on-2-python-backend-fundamentals) | Protocol, collections, errors, async probe | In memory; reset on restart |
| [Day 3 / Hands-on 3](#day-3--hands-on-3-database-integration--python-runtime) | SQLAlchemy, SQLite, transactions, ASGI | SQLite; survives restart |

**Current checkout:** Hands-on 3. Earlier lab instructions and screenshots
describe historical stages, not separate apps. In particular, restarting the
current app does **not** clear devices and alerts.

## Setup and run the current application

Use Python 3.11 or newer, Git, and a terminal at the project root. VS Code and
GitHub Copilot Chat Agent mode are the lab's suggested development tools.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

In another terminal with the same environment activated:

```bash
python -m pytest -q
python -m examples.async_probe_demo
python -m examples.sqlite_crud_demo
```

Open [Swagger UI](http://127.0.0.1:8000/docs) for interactive requests or
[`/openapi.json`](http://127.0.0.1:8000/openapi.json) for the generated API
schema. Stop Uvicorn with Ctrl+C. Run from the project root: the SQLite URL is
relative to the current working directory. Startup creates `netpulse.db` if
needed; it and Python caches are ignored by Git. Do not submit the database.
The tests use isolated repositories or temporary SQLite files and do not use
the app's normal database.

### Current API contract

| Method and path | Result |
| --- | --- |
| `POST /devices` | Register a device; HTTP 201 |
| `GET /devices` | List devices |
| `GET /devices/summary` | Count statuses and return sorted unique types |
| `GET /devices/{device_id}` | Retrieve a device |
| `PATCH /devices/{device_id}/status` | Change status |
| `GET /devices/{device_id}/probe` | Simulate a non-mutating probe |
| `GET /alerts` | List offline-transition alerts |
| `GET /health` | Return `{"status":"ok"}` |

Device types are `router`, `switch`, or `server`; status is `online` or
`offline` and defaults to `online`. Duplicate IDs return 409, unknown devices
return 404, and invalid request data returns 422. The lab asks for IPv4:
use IPv4 addresses in its walkthrough. The current validator uses Pydantic's
`IPvAnyAddress`, which accepts IPv6 as well as IPv4.

An alert is created **only** when an existing device changes from online to
offline. Initial offline registration, an offline-to-online change, and a
repeated offline update do not create an alert.

## Day 1 / Hands-on 1: Network Monitoring Architecture

**Goal and learning:** Build a small modular monolith and understand the
separation between HTTP routes, validated models, service business rules,
repository storage, and event side effects. Learn FastAPI, Pydantic, HTTP
responses, dependency composition, pytest isolation, and Swagger/OpenAPI.

**Built at this stage:** Six original endpoints, an instance-based in-memory
device and alert repository, domain errors, and one alert per
online-to-offline transition. Data survived requests in the same process but
reset on restart. The current checkout retains the in-memory implementation
for service tests, while the running app now uses SQLite.

### Approach, in lab order

1. **Set up the project:** Create the `app/`, `routes/`, `services/`,
   `repositories/`, and `tests/` packages, a virtual environment,
   `requirements.txt`, and a short run guide. Use FastAPI, Uvicorn, Pydantic,
   and pytest; the Day 1 design had no database.
2. **Define models:** In `app/models.py`, define `DeviceCreate`,
   `DeviceResponse`, `StatusUpdate`, and `AlertResponse`; constrain device
   types and statuses and validate IP input. Alert responses contain
   `device_id`, `message`, and `timestamp`.
3. **Implement storage:** In `app/repositories/device_repository.py`, use a
   per-instance dictionary and list for devices and alerts. Expose
   `add_device`, `list_devices`, `get_device`, `update_status`, `save_alert`,
   and `list_alerts`, returning copies where needed.
4. **Add business rules:** In `app/services/device_service.py`, inject the
   repository, reject duplicate IDs and missing devices with domain exceptions,
   and detect transitions. Introduce the offline-alert hook in `app/events.py`;
   complete it in step 6 rather than tying HTTP or storage details to the service.
5. **Expose the API:** Connect the service to `app/routes/devices.py` and
   `app/main.py` using an `APIRouter`. Provide the six original endpoints,
   including `GET /health`, and map domain errors to 409 and 404. Start Uvicorn
   and inspect `/docs`.
6. **Complete alerts:** Create a message and UTC timestamp in
   `app/events.py`, save through the repository, and trigger only on an
   online-to-offline transition. Register a device online, patch it offline
   twice, and confirm only one alert.
7. **Review the contract:** Add Swagger examples for device creation and
   status updates; document 404 and 409 responses. FastAPI generates
   `/openapi.json` from the routes and Pydantic models.
8. **Test and explain the design:** Use fresh in-memory repositories in
   `tests/test_device_service.py`, check registration, errors and alert cases,
   and run `python -m pytest -q`. Explain how the storage layer can later
   change without moving business rules out of the service.

### Run, verify, and result

Follow [Setup and run](#setup-and-run-the-current-application) and the
[Swagger walkthrough](#swagger-walkthrough-current-sqlite-application).
For the original Day 1 scenario, register `RTR-101`, patch it offline twice,
and verify one alert; duplicate registration should return 409. The
current app also exposes the two Day 2 routes. The Day 1 reset-on-restart
behavior applies only to the historical in-memory application.

The original result was six documented endpoints, isolated service tests and a
working alert rule. Day 1 submission evidence consists of the six Swagger
endpoints, successful registration, one alert after two offline updates,
passing pytest output, and a short explanation of the layers.
The Day 1 API and architecture illustrations are retained:

![Day 1 endpoint overview illustration](day1-swagger-ui.png)

<details>
<summary>More Day 1 illustrations</summary>

![Day 1 API example illustration](day1-api-example.png)
![Day 1 architecture illustration](day1-architecture.png)

</details>

## Day 2 / Hands-on 2: Python Backend Fundamentals

**Builds on Day 1:** Keep the existing app, API, shared in-memory repository,
and alert rule while improving the Python design. No database or real network
access was introduced at this stage.

**Goal and learning:** Use `typing.Protocol` and composition, Python
collections, domain exceptions and centralized HTTP handling, and `asyncio`
for simulated I/O waiting. Learn to test business logic independently.

**Built at this stage:** A repository contract, a device summary, centralized
409/404 handlers, a simulated async probe, a sequential/concurrent demo, and
additional focused tests.

### Approach, in lab order

1. **Preserve the baseline:** Review the original six endpoints, repository
   methods and alert rule; check Git status, run pytest, and check `/health`
   before extending the project.
2. **Introduce a contract:** Add `app/repositories/contracts.py` with the
   `DeviceRepository` protocol using the existing method signatures. Keep
   `InMemoryDeviceRepository` structurally compatible and type `DeviceService`
   against the protocol.
3. **Summarize devices:** In `DeviceService`, derive total, online and offline
   counts and sorted unique types from `repository.list_devices()` using
   collections. Add `GET /devices/summary` and its `DeviceSummary` model;
   declare the static route before `/devices/{device_id}`.
4. **Centralize errors:** Map `DeviceAlreadyExistsError` to 409 and
   `DeviceNotFoundError` to 404 in `app/main.py`; leave request validation
   errors to FastAPI/Pydantic as 422.
5. **Simulate async I/O:** Add `app/services/probe.py` with an async probe
   that waits 0.2 seconds and returns the device ID, `reachable: true`, and
   `simulated: true`. The probe route first checks that the device exists; it
   does not contact a device, change status, or create an alert.
6. **Compare waiting strategies:** In `examples/async_probe_demo.py`, reuse
   the probe for three IDs sequentially and with `asyncio.gather`, timing each
   with `time.perf_counter`. Both return three results; the concurrent wait is
   normally shorter.
7. **Test in isolation:** Extend `tests/test_device_service.py` for empty and
   populated summaries, sorted unique types, domain errors, and the probe via
   `asyncio.run`. Continue using a fresh in-memory repository for each test.
8. **Verify the complete workflow:** Run the original endpoints, summary,
   errors and probe in Swagger; confirm repeated offline updates still produce
   one alert. At the end of Day 2, restarting cleared in-memory data. Save the
   work in Git.

### Run, verify, and result

Run `python -m examples.async_probe_demo` and `python -m pytest -q` from the
project root. Use the [Swagger walkthrough](#swagger-walkthrough-current-sqlite-application)
to verify two devices, summary counts, one alert, and a non-mutating probe.
On the current checkout those API requests use SQLite, not Day 2's shared
in-memory store; the in-memory service tests still exercise the earlier
business rules.

Day 2 resulted in eight endpoints, a testable repository interface, and a
deterministic async demonstration. Its submission evidence includes Swagger
endpoints and results, async demo and pytest terminal output, the Git commit,
and the historical README note that in-memory data resets on restart.
These are historical Day 2 screenshots:

![Day 2 Swagger endpoints](day2-swagger-ui.png)

<details>
<summary>Day 2 results: devices, summary, alert and probe</summary>

![Day 2 registered devices](day2-devices.png)
![Day 2 device summary](day2-summary.png)
![Day 2 offline transition alert](day2-alert.png)
![Day 2 simulated device probe](day2-probe.png)

</details>

## Day 3 / Hands-on 3: Database Integration & Python Runtime

**Builds on Day 2:** Replace the running app's in-memory storage with SQLite
through the same `DeviceRepository` contract. Keep `DeviceService`, the API
shapes, summary, error handlers, alert rule and simulated probe. Do not create
a second application, public DELETE endpoint, cloud database, migrations,
authentication, or logging middleware.

**Goal and learning:** Use SQLAlchemy 2.x ORM models and request-scoped
sessions, persist records across restarts, make status and alert writes atomic,
demonstrate CRUD safely, and understand FastAPI, Uvicorn, ASGI, and WSGI.

### Approach, in lab order

1. **Baseline and dependencies:** Confirm the Hands-on 2 endpoints and tests,
   inspect the repository protocol and alert rule, and preserve the starting
   state in Git. Add FastAPI 0.121 or newer and SQLAlchemy 2.x to
   `requirements.txt`; install dependencies and check them with
   `python -m pip show SQLAlchemy`.
2. **SQLite and models:** In `app/db/database.py`, define the SQLAlchemy base,
   `sqlite:///./netpulse.db` engine, session factory, and `get_session()`.
   Set `check_same_thread=False` for SQLite with FastAPI's sync handlers. The
   session dependency commits after successful handling, rolls back exceptions,
   and closes the session. Define `DeviceRow` and `AlertRow` in
   `app/db/models.py`; startup imports the models and creates tables.
   `.gitignore` excludes `netpulse.db`.
3. **Implement the repository:** `app/repositories/sqlalchemy_device_repository.py`
   implements the existing six protocol operations with `Session`, `select()`,
   staged inserts and updates, converting rows back to the existing Pydantic
   response models. It does not commit individual operations.
4. **Wire requests:** `app/dependencies.py` constructs a service and SQLAlchemy
   repository from the function-scoped session dependency. Each request uses
   one session; no in-memory fallback is used by the running API. Routes and
   `DeviceService` contain no SQLAlchemy operations.
5. **Make changes atomic:** For an online-to-offline transition, stage both
   the alert and status change in the same transaction. The session dependency
   commits on success or rolls back on failure. The rollback test deliberately
   raises before commit and checks a new session sees neither change.
6. **Demonstrate CRUD and restart:** Use POST for Create, GET for Read and
   PATCH for Update. Run `python -m examples.sqlite_crud_demo` to demonstrate
   Delete using `session.delete()` against a temporary database, not production
   data. Restart Uvicorn and verify saved devices and alerts remain.
7. **Test isolated databases:** `tests/test_sqlalchemy_repository.py` creates
   a temporary SQLite file and schema per test and disposes its engine. Tests
   cover create/read/update, summary, domain errors, alert behavior, rollback
   and persistence in another session. The original in-memory tests and
   `asyncio.run` probe test remain in `tests/test_device_service.py`.
8. **Run and record the result:** Start Uvicorn, use `/docs`, follow the
   walkthrough below, restart, run pytest and verify the database and caches
   are ignored by Git. Capture the lab's requested screenshots and commit the
   work; do not include `netpulse.db`.

### Python runtime and transactions

Uvicorn is the **ASGI server**; FastAPI is the **ASGI application**. ASGI
supports async endpoints such as the simulated probe, unlike the older
synchronous WSGI interface. The probe offloads its synchronous database lookup
to a worker thread; normal synchronous `def` database handlers are also run
outside the async event loop by FastAPI.

The function-scoped yield dependency completes the transaction before the HTTP
response is sent. Successful requests commit once; exceptions roll back and
propagate. A device status change and its alert are therefore saved or rolled
back together. SQLite is local to the directory from which the app is started.

### Swagger walkthrough: current SQLite application

For the exact counts, start with an **empty disposable** lab database. Do not
delete an existing database unless its contents are disposable; otherwise use
fresh IDs and adjust expected counts and alert totals.

1. Start the app from the project root and open `/docs`. Check `GET /health`
   returns `{"status":"ok"}`.
2. Use `POST /devices` to create the first device (HTTP 201):

   ```json
   {
     "device_id": "RTR-101",
     "name": "Branch Router",
     "device_type": "router",
     "ip_address": "192.168.10.1",
     "status": "online"
   }
   ```

3. Create the second device with `POST /devices`:

   ```json
   {
     "device_id": "SW-102",
     "name": "Floor Switch",
     "device_type": "switch",
     "ip_address": "192.168.10.2",
     "status": "online"
   }
   ```

4. Check `GET /devices`, `GET /devices/RTR-101`, and
   `GET /devices/summary`. With an empty starting database the summary is
   `total_devices: 2`, `online_count: 2`, `offline_count: 0`, and
   `device_types: ["router", "switch"]`.
5. Use `PATCH /devices/RTR-101/status` with `{"status":"offline"}`.
   `GET /alerts` shows one new alert. Repeat the patch: there is no second
   alert. The summary now reports one online and one offline device.
6. Run `GET /devices/RTR-101/probe`: it returns the ID with `reachable: true`
   and `simulated: true`. Check that the saved status and alerts did not change.
7. Stop and restart Uvicorn **without deleting the database**. The devices,
   summary and alert remain. Check duplicate registration returns 409, a
   missing device returns 404, and invalid input returns 422.
8. Run `python -m pytest -q` and `python -m examples.sqlite_crud_demo`.
   Check `GET /devices` before and after the tests: the live records are
   unchanged. `git check-ignore netpulse.db __pycache__/example.pyc` checks
   the ignore rules.

**Result:** Devices and alerts persist across restarts; status and alert writes
share a transaction. The temporary CRUD example does not modify the live
database. The lab requests evidence of Swagger endpoints, devices and summary,
the single alert, data after restart, pytest output, and the Git commit.

**Screenshot note:** No Day 3 screenshot is included in this repository. The
image below is the existing **Day 2** summary screenshot; it illustrates the
same summary response but is **not evidence of SQLite persistence or a Day 3
restart**. Capture a new screenshot after the walkthrough for Day 3 evidence.

![Historical Day 2 device summary, not Day 3 persistence evidence](day2-summary.png)

## Project files

| Path | Purpose |
| --- | --- |
| `app/main.py` | FastAPI app, startup schema creation and domain exception handlers |
| `app/models.py` | Pydantic request and response models |
| `app/events.py` | UTC offline-alert creation through the repository |
| `app/routes/devices.py` | HTTP endpoints and simulated-probe route |
| `app/services/device_service.py` | Business rules and collection-based summary |
| `app/services/probe.py` | Simulated asynchronous probe |
| `app/repositories/contracts.py` | `DeviceRepository` protocol |
| `app/repositories/device_repository.py` | Historical in-memory implementation, still used by tests |
| `app/repositories/sqlalchemy_device_repository.py` | SQLite-backed repository |
| `app/db/database.py`, `app/db/models.py` | Engine, session dependency, base and ORM tables |
| `app/dependencies.py` | Per-request repository and service wiring |
| `examples/async_probe_demo.py` | Sequential and concurrent simulated probes |
| `examples/sqlite_crud_demo.py` | CRUD demonstration in a temporary SQLite database |
| `tests/` | In-memory service and isolated SQLite tests |
| `requirements.txt`, `.gitignore` | Dependencies and local-file exclusions |

The older [architecture notes](ARCHITECTURE.md) and
[Day 1 deliverables](DELIVERABLES.md) describe the in-memory stage; their
historical counts and wiring do not describe the current SQLite app.

## Troubleshooting

- **Import error / `ModuleNotFoundError`:** Activate the project environment,
  install `requirements.txt`, and run commands from the project root.
- **`no such table`:** Start the app so startup creates the schema; check the
  working directory and intended SQLite file. Tests create their own schemas.
- **SQLite thread error:** Check the engine's `check_same_thread=False` and
  request-scoped session configuration.
- **Missing records after restart:** Confirm the same working directory and
  `sqlite:///./netpulse.db` URL were used; do not remove the database.
- **Summary returns 404:** Check that the static summary route is declared
  before the dynamic device-ID route, then restart Uvicorn.
- **Unexpected 422:** Check field names, allowed device type/status values,
  and IP format. A duplicate ID gives 409; a missing device gives 404.
- **Unexpected alert counts:** Check the previous status and use a clean
  disposable database or fresh IDs; only online-to-offline creates an alert.
- **Port or startup problems:** Stop the previous Uvicorn process and inspect
  its terminal output before restarting.
