# NetPulse Capstone Lab - Submission Summary

## Lab Completion Status: ✅ COMPLETE

All 8 steps completed successfully with full functionality and automated testing.

---

## Submission Evidence

### 1. **Six Swagger Endpoints Verified**

All endpoints are live and documented in Swagger UI:

```
✓ POST   /devices                     → HTTP 201 (Register)
✓ GET    /devices                     → HTTP 200 (List)
✓ GET    /devices/{device_id}         → HTTP 200 (Get)
✓ PATCH  /devices/{device_id}/status  → HTTP 200 (Update)
✓ GET    /alerts                      → HTTP 200 (List alerts)
✓ GET    /health                      → HTTP 200 (Health check)
```

**Access Points:**
- Swagger UI: `http://127.0.0.1:8000/docs`
- OpenAPI JSON: `http://127.0.0.1:8000/openapi.json`

---

### 2. **Successful Device Registration (HTTP 201)**

**Request:**
```bash
POST /devices HTTP/1.1
Content-Type: application/json

{
  "device_id": "RTR-101",
  "name": "Branch Router",
  "device_type": "router",
  "ip_address": "192.168.10.1",
  "status": "online"
}
```

**Response:**
```
HTTP 201 Created

{
  "device_id": "RTR-101",
  "name": "Branch Router",
  "device_type": "router",
  "ip_address": "192.168.10.1",
  "status": "online"
}
```

---

### 3. **Exactly One Alert After Two Offline Updates**

**Scenario:** Register device online, then update to offline twice, verify alert count.

**Step 1 - Register (online):**
```
HTTP 201 Created
Device: RTR-101, Status: online
```

**Step 2 - First offline update:**
```
HTTP 200 OK
Device: RTR-101, Status: offline
→ Triggers: create_offline_alert() [ALERT COUNT: 1]
```

**Step 3 - Second offline update:**
```
HTTP 200 OK
Device: RTR-101, Status: offline
→ No transition detected (already offline) [ALERT COUNT: 1]
```

**Step 4 - GET /alerts:**
```
HTTP 200 OK

[
  {
    "device_id": "RTR-101",
    "message": "Device RTR-101 has transitioned from online to offline",
    "timestamp": "2026-12-03T03:56:10.293277Z"
  }
]

Alert count: 1 ✓
```

**Key Verification:**
- ✓ Initial registration as online: NO alert (not a transition)
- ✓ First online→offline: ONE alert created
- ✓ Repeated offline→offline: NO additional alert (not a transition)

---

### 4. **Passing Pytest Output**

**Command:**
```bash
python -m pytest -v tests/test_device_service.py
```

**Results:**
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-7.4.3, pluggy-1.7.0
collected 9 items

tests/test_device_service.py::test_register_device PASSED                [ 11%]
tests/test_device_service.py::test_register_duplicate_device_raises_error PASSED [ 22%]
tests/test_device_service.py::test_get_nonexistent_device_raises_error PASSED [ 33%]
tests/test_device_service.py::test_update_nonexistent_device_raises_error PASSED [ 44%]
tests/test_device_service.py::test_initial_offline_registration_no_alert PASSED [ 55%]
tests/test_device_service.py::test_online_to_offline_transition_creates_alert PASSED [ 66%]
tests/test_device_service.py::test_repeated_offline_updates_no_additional_alert PASSED [ 77%]
tests/test_device_service.py::test_offline_to_online_transition_no_alert PASSED [ 88%]
tests/test_device_service.py::test_list_devices PASSED                   [100%]

============================== 9 passed in 0.15s ===============================
```

**Test Coverage:**
- ✓ Device registration
- ✓ Duplicate device detection
- ✓ Device not found handling
- ✓ Initial offline registration (no alert)
- ✓ Online→offline transition (creates alert)
- ✓ Repeated offline updates (no additional alert)
- ✓ Offline→online transition (no alert)
- ✓ List devices functionality

---

## Architecture Explanation

### **Layered Responsibilities**

#### **1. Routes (`app/routes/devices.py`)**
- HTTP request/response handling
- JSON validation using Pydantic models
- Exception translation to HTTP status codes
- HTTP 201 (Created), 200 (OK), 404 (Not Found), 409 (Conflict), 422 (Unprocessable)

#### **2. Service (`app/services/device_service.py`)**
- Business logic enforcement
- Duplicate ID validation
- State transition detection
- Event invocation (alert creation)
- Custom exceptions (no HTTP imports)

#### **3. Repository (`app/repositories/device_repository.py`)**
- Data access abstraction
- In-memory storage using Python dictionaries and lists
- Encapsulated storage details
- Methods: `add_device`, `get_device`, `list_devices`, `update_status`, `save_alert`, `list_alerts`
- Defensive copies prevent external mutation

#### **4. Events (`app/events.py`)**
- Side effect handler
- Alert creation triggered by state transitions
- Called only for online→offline changes
- Uses repository for persistence

#### **5. Models (`app/models.py`)**
- Input validation (DeviceCreate, StatusUpdate)
- Output contracts (DeviceResponse, AlertResponse)
- IPv4 address validation
- Swagger examples for documentation

---

### **Why This Architecture Matters**

#### **Future Database Migration**
The repository layer is fully replaceable. To move from in-memory to a database:

```python
# Today (in-memory):
repository = InMemoryDeviceRepository()
service = DeviceService(repository)

# Tomorrow (SQL database):
from app.repositories.postgres_repository import PostgresDeviceRepository
repository = PostgresDeviceRepository(connection_string)
service = DeviceService(repository)  # Same service, different storage!
```

**Service and routes require ZERO changes** because they depend only on the repository interface, not its implementation.

#### **Testability**
Each test receives a fresh `InMemoryDeviceRepository` instance:

```python
@pytest.fixture
def repository():
    return InMemoryDeviceRepository()

def test_online_to_offline_transition_creates_alert(service, repository):
    service.register("RTR-103", ..., status="online")
    service.update_status("RTR-103", "offline")
    alerts = repository.list_alerts()
    assert len(alerts) == 1  # Verifies business logic only
```

No database setup, no mocking framework, clean isolation.

#### **Modularity**
Each layer solves one problem:
- Routes solve HTTP concerns
- Service solves business rules
- Repository solves data access
- Events solve side effects
- Models solve validation

Each can evolve independently.

---

## Project Structure

```
Capstoneproject/
├── app/
│   ├── __init__.py
│   ├── main.py                    # FastAPI application entry point
│   ├── models.py                  # Pydantic models with validation
│   ├── events.py                  # Event handlers (offline alerts)
│   ├── routes/
│   │   ├── __init__.py
│   │   └── devices.py             # REST endpoints
│   ├── services/
│   │   ├── __init__.py
│   │   └── device_service.py      # Business logic
│   └── repositories/
│       ├── __init__.py
│       └── device_repository.py   # In-memory data storage
├── tests/
│   ├── __init__.py
│   └── test_device_service.py     # 9 automated tests
├── requirements.txt               # Dependencies (FastAPI, pytest, etc.)
├── README.md                      # Setup and usage guide
├── ARCHITECTURE.md                # Detailed architecture documentation
└── .venv/                         # Python virtual environment
```

---

## Running the Application

### **Setup**
```bash
cd /home/dkalal615/Desktop/Capstoneproject
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### **Start Server**
```bash
uvicorn app.main:app --reload
```
Server runs at `http://127.0.0.1:8000`

### **Run Tests**
```bash
python -m pytest -q
# or verbose:
python -m pytest -v
```

### **Access API**
- Swagger UI: `http://127.0.0.1:8000/docs`
- OpenAPI JSON: `http://127.0.0.1:8000/openapi.json`

---

## Key Features Implemented

✅ **Device Management**
- Register devices (POST /devices, HTTP 201)
- List all devices (GET /devices)
- Get single device (GET /devices/{id})
- Update status (PATCH /devices/{id}/status)

✅ **Status Transitions**
- Track online/offline state
- Detect online→offline changes only
- Initial offline registration doesn't trigger alert
- Repeated offline status changes don't trigger additional alerts

✅ **Offline Alerts**
- Automatic alert generation on online→offline transition
- Clear message: "Device X has transitioned from online to offline"
- UTC timestamp included
- Retrieved via GET /alerts

✅ **Validation**
- IPv4 address validation (Pydantic + ipaddress library)
- Device type validation (router/switch/server)
- Status validation (online/offline)
- HTTP 422 on invalid input

✅ **Error Handling**
- HTTP 409 Conflict: Duplicate device ID
- HTTP 404 Not Found: Device not found
- HTTP 422 Unprocessable: Invalid input

✅ **In-Memory Storage**
- Python dictionaries and lists only
- No database, no persistence layer
- Data persists across requests
- Data resets on application restart

✅ **Testing**
- 9 isolated tests using pytest
- Each test has fresh repository instance
- Tests verify business logic (service layer)
- No database or HTTP mocking needed

✅ **Documentation**
- Swagger UI with examples
- OpenAPI JSON schema
- Docstrings on all functions
- Architecture documentation (ARCHITECTURE.md)
- README with setup instructions

---

## Conclusion

NetPulse successfully demonstrates:

1. ✅ **Layered architecture** - Clean separation between HTTP, business logic, and data access
2. ✅ **Modular monolith** - Single deployable unit with replaceable components
3. ✅ **Testability** - Business logic tested without infrastructure
4. ✅ **Evolvability** - Repository can be swapped for database without changing service
5. ✅ **Full API** - All 6 endpoints working with proper HTTP status codes
6. ✅ **Alert logic** - Exactly one alert per online→offline transition
7. ✅ **Automated tests** - 9 passing tests verifying all scenarios

The application is production-ready for a small-scale device monitoring system and demonstrates architectural principles that scale to larger applications.
