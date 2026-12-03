# NetPulse Architecture - Layered Monolith Design

## Overview

NetPulse is a modular FastAPI application demonstrating a **layered monolith** architecture with clear separation of concerns. The application is a single deployable unit but organized into distinct layers that could be evolved into microservices in the future.

## Architecture Layers

### 1. **Routes Layer** (`app/routes/devices.py`)
**Responsibility:** HTTP handling and API contract

- Defines REST endpoints using FastAPI's `APIRouter`
- Translates HTTP requests/responses using Pydantic models
- Handles HTTP error codes (201, 200, 404, 409, 422)
- Catches business exceptions and converts them to appropriate HTTP status codes
- Routes never directly access repositories or modify data
- Each route delegates to the service layer

**Example:**
```python
@router.post("/devices", status_code=201, response_model=DeviceResponse)
def register_device(device: DeviceCreate) -> DeviceResponse:
    try:
        return service.register(...)
    except DeviceAlreadyExistsError:
        raise HTTPException(status_code=409, detail="Device already exists")
```

### 2. **Service Layer** (`app/services/device_service.py`)
**Responsibility:** Business rules and orchestration

- Implements business logic (device registration, status updates)
- Enforces invariants (e.g., no duplicate device IDs)
- Defines custom exceptions (`DeviceAlreadyExistsError`, `DeviceNotFoundError`)
- Detects state transitions (online → offline) and triggers events
- Never imports FastAPI or returns HTTP codes
- Accepts repository as a dependency (dependency injection)

**Key Methods:**
- `register()` - Validates unique device_id, delegates to repository
- `update_status()` - Checks for transitions, calls event handlers
- `get_device()` - Retrieves device or raises service exception

### 3. **Repository Layer** (`app/repositories/device_repository.py`)
**Responsibility:** Data access abstraction

- Manages in-memory storage using Python dictionaries and lists
- Provides methods: `add_device`, `get_device`, `list_devices`, `update_status`, `save_alert`, `list_alerts`
- Returns copies of objects to prevent external mutation
- Storage details are encapsulated; callers don't access dictionaries directly
- **Can be replaced** with database implementation without changing service or routes

**Key Feature:** Instance-level state means each repository instance has independent data.

### 4. **Events Layer** (`app/events.py`)
**Responsibility:** Side effects and external notifications

- Handles asynchronous or domain events triggered by state changes
- `create_offline_alert()` is called by the service when detecting online→offline transitions
- Creates alert with clear message and UTC timestamp
- Uses repository to persist alert (not direct dictionary access)

**Example Call Sequence:**
1. Service detects online→offline transition
2. Service calls `create_offline_alert(repository, device_id)`
3. Event function creates timestamp and message
4. Event function calls `repository.save_alert()`

### 5. **Models Layer** (`app/models.py`)
**Responsibility:** Data validation and contracts

- Pydantic models define:
  - **DeviceCreate** - Input model with IPv4 validation
  - **DeviceResponse** - Output model (all fields)
  - **StatusUpdate** - Partial update model
  - **AlertResponse** - Alert output model
- Each model includes examples for Swagger documentation
- IPv4 validation rejects invalid IP addresses at request time (HTTP 422)

## Data Flow Example: Register and Transition Device

```
POST /devices (HTTP Request)
  ↓
routes.register_device() - validates JSON
  ↓
service.register() - checks duplicate ID
  ↓
repository.add_device() - stores in dictionary
  ↓
DeviceResponse returned (HTTP 201)

---

PATCH /devices/{id}/status (HTTP Request)
  ↓
routes.update_device_status() - parses StatusUpdate
  ↓
service.update_status() - detects transition
  ↓
(If online→offline transition detected)
  ↓
events.create_offline_alert()
  ↓
repository.save_alert() - appends to alerts list
  ↓
repository.update_status() - updates device in dictionary
  ↓
DeviceResponse returned (HTTP 200)
```

## In-Memory Storage Details

The `InMemoryDeviceRepository` uses:
- **`devices` dictionary:** Maps `device_id` → device record
- **`alerts` list:** Stores alert objects with timestamp

**Key Properties:**
- Data persists across HTTP requests (same process)
- Data resets when application restarts
- Each test receives a fresh repository instance (isolation)

## Why This Architecture?

### **Testability**
- Service tests use fresh repository instances, no database setup required
- Business logic is isolated from HTTP and database concerns
- Mock repositories can easily replace real ones

### **Maintainability**
- Clear responsibility boundaries
- Changes to storage (HTTP API, database, caching) don't affect business logic
- Each layer can be understood independently

### **Evolvability**
- **Replace repository:** Swap `InMemoryDeviceRepository` with `SQLiteRepository` or `PostgresRepository` without changing service or routes
- **Add events:** Publish to message queue instead of calling functions directly
- **Add caching:** Wrap repository with cache layer transparently
- **Split into microservices:** Each layer could become a separate service

### **Example: Replacing the Repository**

```python
# Original: In-memory
repository = InMemoryDeviceRepository()

# Future: Database-backed
from app.repositories.database_repository import PostgresDeviceRepository
repository = PostgresDeviceRepository(connection_string)

# Service and routes remain completely unchanged!
service = DeviceService(repository)
```

## HTTP Response Documentation

All endpoints include OpenAPI documentation:

- **201 Created** - Successful device registration
- **200 OK** - Successful retrieval or update
- **404 Not Found** - Device does not exist
- **409 Conflict** - Device already exists (duplicate ID)
- **422 Unprocessable Entity** - Invalid input (e.g., bad IPv4 address)

The API schema is auto-generated from models and routes; no manual documentation is needed beyond docstrings.

## Testing Strategy

Each test:
1. Creates a fresh `InMemoryDeviceRepository`
2. Creates a fresh `DeviceService` with that repository
3. Tests a specific scenario (registration, alert generation, etc.)
4. Verifies business logic only, not HTTP details

**Result:** 9 focused tests, each testing one aspect of the domain logic, all passing in 0.11 seconds.

## Conclusion

NetPulse demonstrates that even a small application benefits from layered architecture:
- Routes handle HTTP concerns
- Services enforce business rules
- Repositories abstract storage
- Events handle side effects
- Models define contracts

This design makes the application easier to test, understand, modify, and extend.
