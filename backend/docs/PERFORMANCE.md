# Performance & Load Testing Strategy

**Document Version**: 1.0
**Last Updated**: 2025-10-22
**Status**: Strategy Document (Implementation Optional)

---

## Table of Contents

1. [Overview](#overview)
2. [Performance Considerations](#performance-considerations)
3. [Database Indexing Strategy](#database-indexing-strategy)
4. [Caching Recommendations](#caching-recommendations)
5. [Load Testing Approach](#load-testing-approach)
6. [Monitoring Recommendations](#monitoring-recommendations)
7. [Performance Benchmarks](#performance-benchmarks)
8. [Optimization Guidelines](#optimization-guidelines)

---

## Overview

This document outlines the performance strategy for the FastAPI Task Management System. While the system is designed for production use, this document provides guidance on performance testing, optimization, and monitoring for different scales of deployment.

### Performance Goals

| Metric | Target | Critical |
|--------|--------|----------|
| API Response Time (p50) | < 100ms | < 200ms |
| API Response Time (p95) | < 300ms | < 500ms |
| API Response Time (p99) | < 500ms | < 1000ms |
| Database Query Time | < 50ms | < 100ms |
| Concurrent Users | 100+ | 50+ |
| Requests per Second | 100+ | 50+ |
| CPU Usage | < 70% | < 85% |
| Memory Usage | < 512MB | < 1GB |

---

## Performance Considerations

### Current Architecture Performance Characteristics

**Strengths**:
- FastAPI's async capabilities (even with sync ORM)
- SQLAlchemy efficient query generation
- Connection pooling out of the box
- Minimal middleware overhead
- JSON:API response caching opportunities

**Potential Bottlenecks**:
- Synchronous SQLAlchemy ORM calls
- N+1 query problem with relationships
- JSON:API formatting overhead
- JWT token validation on every request
- Slug collision checking on task creation

### Expected Performance Profile

**Low Load (< 10 concurrent users)**:
- Response times: 20-50ms
- CPU: < 10%
- Memory: 100-200MB
- Database connections: 1-5

**Medium Load (10-50 concurrent users)**:
- Response times: 50-150ms
- CPU: 20-40%
- Memory: 200-400MB
- Database connections: 5-20

**High Load (50-100 concurrent users)**:
- Response times: 100-300ms
- CPU: 40-70%
- Memory: 400-512MB
- Database connections: 20-50

**Critical Load (> 100 concurrent users)**:
- Response times: May exceed targets
- CPU: 70-85%
- Memory: 512MB-1GB
- Database connections: Pool exhaustion risk
- **Recommendation**: Scale horizontally or optimize

---

## Database Indexing Strategy

### Current Indexes (Auto-created)

All primary keys and foreign keys automatically have indexes:

```sql
-- Primary Keys (Auto-indexed)
users.id
tasks.id
roles.id
permissions.id

-- Foreign Keys (Auto-indexed)
tasks.created_by_id
tasks.assigned_to_id
user_roles.user_id
user_roles.role_id
role_permissions.role_id
role_permissions.permission_id
```

### Recommended Additional Indexes

**High Priority** (Should implement immediately):

```sql
-- User lookups by email (authentication)
CREATE INDEX idx_users_email ON users(email);

-- Task filtering by status (common query)
CREATE INDEX idx_tasks_status ON tasks(status);

-- Task filtering by slug (unique lookups)
CREATE UNIQUE INDEX idx_tasks_slug ON tasks(slug);

-- Composite index for task visibility queries
CREATE INDEX idx_tasks_assigned_to_created_by ON tasks(assigned_to_id, created_by_id);

-- Task sorting by created_at (default sort)
CREATE INDEX idx_tasks_created_at ON tasks(created_at DESC);
```

**Medium Priority** (Implement if performance issues):

```sql
-- Task full-text search
CREATE FULLTEXT INDEX idx_tasks_search ON tasks(title, description);

-- User role lookups
CREATE INDEX idx_user_roles_user_id ON user_roles(user_id);
CREATE INDEX idx_role_permissions_role_id ON role_permissions(role_id);

-- Updated timestamp filtering
CREATE INDEX idx_tasks_updated_at ON tasks(updated_at DESC);
```

**Low Priority** (Nice to have):

```sql
-- Composite index for complex filters
CREATE INDEX idx_tasks_status_assigned_to ON tasks(status, assigned_to_id);

-- User lookup by name (admin searches)
CREATE INDEX idx_users_name ON users(name);
```

### Index Maintenance

```sql
-- Check index usage (MariaDB 10.5+)
SELECT
    table_schema,
    table_name,
    index_name,
    rows_read
FROM information_schema.STATISTICS
WHERE table_schema = 'Tasks';

-- Rebuild indexes if needed
OPTIMIZE TABLE tasks;
OPTIMIZE TABLE users;
```

---

## Caching Recommendations

### What to Cache

**1. JWT Token User Data** (High Priority):
- Cache user object after first token validation
- Duration: Until token expiration (1 hour)
- Benefit: Avoid DB query on every authenticated request
- Implementation: Redis or in-memory cache

```python
# Pseudocode
async def get_current_user_cached(token: str):
    cache_key = f"user_token:{token}"
    user = await redis.get(cache_key)
    if not user:
        user = validate_token_and_load_user(token)
        await redis.setex(cache_key, 3600, user)
    return user
```

**2. User Permissions** (High Priority):
- Cache permission list after loading
- Duration: 15-30 minutes
- Benefit: Avoid complex join queries
- Implementation: Redis with user_id key

```python
# Pseudocode
async def get_user_permissions_cached(user_id: int):
    cache_key = f"user_permissions:{user_id}"
    permissions = await redis.get(cache_key)
    if not permissions:
        permissions = load_permissions_from_db(user_id)
        await redis.setex(cache_key, 900, permissions)  # 15 min
    return permissions
```

**3. Roles and Permissions Metadata** (Medium Priority):
- Cache all roles and permissions
- Duration: 1 hour (or invalidate on update)
- Benefit: Reduce DB load for common lookups
- Implementation: Application-level cache (LRU)

**4. JSON:API Formatted Responses** (Low Priority):
- Cache formatted task lists
- Duration: 30-60 seconds
- Benefit: Skip JSON serialization overhead
- Caveat: Complex cache invalidation

### What NOT to Cache

- Task details (too dynamic, frequently updated)
- User-specific task lists (visibility rules too complex)
- Search results (too variable)
- Authentication tokens (security risk)

### Cache Invalidation Strategy

**Immediate Invalidation**:
- User permissions cache when role assigned/removed
- Role permissions cache when role updated
- User data cache on user update

**Time-based Expiration**:
- JWT token user data: 1 hour (matches token expiration)
- Permissions: 15 minutes
- Roles metadata: 1 hour

### Recommended Caching Technology

**Development/Small Scale**:
- Python `functools.lru_cache` for in-memory caching
- No additional infrastructure needed

**Production/Medium Scale**:
- Redis for distributed caching
- FastAPI cache libraries (fastapi-cache2)

**Production/Large Scale**:
- Redis Cluster for high availability
- Separate cache servers
- Cache monitoring and metrics

---

## Load Testing Approach

### Tool Recommendation: Locust

**Why Locust**:
- Python-based (matches our stack)
- Easy to write test scenarios
- Web UI for monitoring
- Distributed load testing support

### Installation

```bash
pip install locust
```

### Basic Load Test Script

Create `locustfile.py`:

```python
from locust import HttpUser, task, between
import random


class TaskManagementUser(HttpUser):
    wait_time = between(1, 3)  # Wait 1-3 seconds between tasks

    def on_start(self):
        """Login and get token."""
        response = self.client.post("/api/v1/auth/login", data={
            "username": "manager@example.com",
            "password": "Manager123!"
        })
        self.token = response.json()["access_token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}

    @task(3)  # 3x weight (most common operation)
    def list_tasks(self):
        """List tasks with pagination."""
        self.client.get(
            "/api/v1/tasks?page[number]=1&page[size]=20",
            headers=self.headers,
            name="/api/v1/tasks (list)"
        )

    @task(2)
    def get_task(self):
        """Get single task by ID."""
        task_id = random.randint(1, 100)
        self.client.get(
            f"/api/v1/tasks/{task_id}",
            headers=self.headers,
            name="/api/v1/tasks/:id (get)"
        )

    @task(1)
    def create_task(self):
        """Create new task."""
        self.client.post(
            "/api/v1/tasks",
            headers=self.headers,
            json={
                "title": f"Load Test Task {random.randint(1, 10000)}",
                "description": "Performance testing task"
            },
            name="/api/v1/tasks (create)"
        )

    @task(1)
    def filter_tasks(self):
        """Filter tasks by status."""
        status = random.choice(["todo", "in_progress", "done"])
        self.client.get(
            f"/api/v1/tasks?filter[status]={status}",
            headers=self.headers,
            name="/api/v1/tasks (filter)"
        )

    @task(1)
    def auth_me(self):
        """Check current user."""
        self.client.get(
            "/api/v1/auth/me",
            headers=self.headers,
            name="/api/v1/auth/me"
        )


class AdminUser(HttpUser):
    wait_time = between(2, 5)

    def on_start(self):
        response = self.client.post("/api/v1/auth/login", data={
            "username": "admin@example.com",
            "password": "Admin123!"
        })
        self.token = response.json()["access_token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}

    @task
    def list_users(self):
        """Admin lists users."""
        self.client.get(
            "/api/v1/users?page[number]=1&page[size]=10",
            headers=self.headers,
            name="/api/v1/users (list)"
        )

    @task
    def list_roles(self):
        """Admin lists roles."""
        self.client.get(
            "/api/v1/roles",
            headers=self.headers,
            name="/api/v1/roles (list)"
        )
```

### Running Load Tests

**Basic Test**:
```bash
# Test with 10 users, spawn rate 1 user/second
locust -f locustfile.py --host=http://localhost:8000 --users 10 --spawn-rate 1
```

**Web UI**:
```bash
# Start Locust web UI
locust -f locustfile.py --host=http://localhost:8000

# Open browser: http://localhost:8089
```

**Headless Mode** (CI/CD):
```bash
# Run for 2 minutes with 50 users
locust -f locustfile.py --host=http://localhost:8000 \
    --users 50 --spawn-rate 5 --run-time 2m --headless
```

### Test Scenarios

**Scenario 1: Normal Load**:
- Users: 20
- Spawn rate: 2/second
- Duration: 5 minutes
- Expected: < 200ms p95 response time

**Scenario 2: Peak Load**:
- Users: 50
- Spawn rate: 5/second
- Duration: 10 minutes
- Expected: < 500ms p95 response time

**Scenario 3: Stress Test**:
- Users: 100
- Spawn rate: 10/second
- Duration: 5 minutes
- Expected: Identify breaking point

**Scenario 4: Endurance Test**:
- Users: 30
- Spawn rate: 3/second
- Duration: 1 hour
- Expected: No memory leaks, stable performance

### Metrics to Monitor

**Application Metrics**:
- Request rate (requests/second)
- Response time (p50, p95, p99)
- Error rate (%)
- Response size

**System Metrics**:
- CPU usage (%)
- Memory usage (MB)
- Network I/O (MB/s)
- Disk I/O (MB/s)

**Database Metrics**:
- Active connections
- Query execution time
- Slow query count
- Table locks

---

## Monitoring Recommendations

### Application Monitoring

**Recommended Tools**:

**1. Prometheus + Grafana** (Open Source):
- Metrics collection
- Dashboards
- Alerting

```python
# Add to requirements-dev.txt
prometheus-client
prometheus-fastapi-instrumentator
```

**2. Sentry** (Error Tracking):
- Exception tracking
- Performance monitoring
- User context

```python
# Add to requirements.txt
sentry-sdk[fastapi]
```

**3. Datadog / New Relic** (Commercial):
- Full-stack monitoring
- APM (Application Performance Monitoring)
- Infrastructure monitoring

### Key Metrics to Track

**API Metrics**:
```python
# Instrument with Prometheus
from prometheus_fastapi_instrumentator import Instrumentator

instrumentator = Instrumentator()
instrumentator.instrument(app).expose(app)

# Metrics exposed:
# - http_requests_total
# - http_request_duration_seconds
# - http_requests_in_progress
```

**Custom Metrics**:
```python
from prometheus_client import Counter, Histogram

# Task operations
task_created_total = Counter('task_created_total', 'Total tasks created')
task_assignment_duration = Histogram('task_assignment_duration_seconds',
                                     'Time to assign task')

# Authentication
auth_login_total = Counter('auth_login_total', 'Total login attempts')
auth_login_failures = Counter('auth_login_failures', 'Failed login attempts')

# Database
db_query_duration = Histogram('db_query_duration_seconds',
                              'Database query duration')
db_connections_active = Gauge('db_connections_active',
                              'Active database connections')
```

### Alerting Rules

**Critical Alerts**:
- Error rate > 5% for 5 minutes
- p95 response time > 1000ms for 5 minutes
- API endpoint down
- Database connection failures

**Warning Alerts**:
- Error rate > 1% for 10 minutes
- p95 response time > 500ms for 10 minutes
- CPU usage > 80% for 15 minutes
- Memory usage > 80%

### Health Checks

Current health check:
```python
@app.get("/health")
async def health_check():
    return {"status": "healthy"}
```

**Enhanced Health Check**:
```python
@app.get("/health")
async def health_check(db: Session = Depends(get_db)):
    # Check database
    try:
        db.execute("SELECT 1")
        db_status = "healthy"
    except:
        db_status = "unhealthy"

    # Check memory
    import psutil
    mem = psutil.virtual_memory()

    return {
        "status": "healthy" if db_status == "healthy" else "degraded",
        "database": db_status,
        "memory_percent": mem.percent,
        "timestamp": datetime.now(datetime.UTC).isoformat()
    }
```

---

## Performance Benchmarks

### Expected Performance (No Optimization)

**Hardware**: 2 CPU cores, 4GB RAM, SSD storage

| Endpoint | Method | Avg Response | p95 Response | RPS |
|----------|--------|--------------|--------------|-----|
| GET /health | GET | 2ms | 5ms | 1000+ |
| POST /auth/login | POST | 150ms | 250ms | 50 |
| GET /auth/me | GET | 20ms | 40ms | 200 |
| GET /tasks | GET | 30ms | 80ms | 150 |
| POST /tasks | POST | 40ms | 90ms | 100 |
| GET /tasks/:id | GET | 25ms | 60ms | 180 |
| PATCH /tasks/:id | PATCH | 35ms | 85ms | 120 |

**Notes**:
- Login is slow due to bcrypt hashing (intentional security measure)
- Task operations assume < 1000 total tasks
- Concurrent users: 20-30

### Expected Performance (With Optimization)

**Optimizations**: Indexes, caching, connection pooling

| Endpoint | Method | Avg Response | p95 Response | RPS |
|----------|--------|--------------|--------------|-----|
| GET /health | GET | 1ms | 3ms | 2000+ |
| POST /auth/login | POST | 120ms | 200ms | 80 |
| GET /auth/me | GET | 5ms | 15ms | 500 |
| GET /tasks | GET | 15ms | 40ms | 300 |
| POST /tasks | POST | 25ms | 60ms | 200 |
| GET /tasks/:id | GET | 10ms | 30ms | 400 |
| PATCH /tasks/:id | PATCH | 20ms | 50ms | 250 |

**Improvement**:
- 30-50% faster response times
- 2-3x higher throughput
- Supports 50-100 concurrent users

---

## Optimization Guidelines

### Database Query Optimization

**1. Use Eager Loading** (Prevent N+1 queries):

```python
# BAD: N+1 queries
tasks = db.query(Task).all()
for task in tasks:
    print(task.created_by.name)  # Separate query per task!

# GOOD: Eager loading
from sqlalchemy.orm import joinedload

tasks = db.query(Task).options(
    joinedload(Task.created_by),
    joinedload(Task.assigned_to)
).all()
```

**2. Use Select Specific Columns**:

```python
# BAD: Select all columns
tasks = db.query(Task).all()

# GOOD: Select only needed columns
tasks = db.query(Task.id, Task.title, Task.status).all()
```

**3. Batch Operations**:

```python
# BAD: Individual inserts
for task_data in tasks:
    task = Task(**task_data)
    db.add(task)
    db.commit()  # Commit per task

# GOOD: Bulk insert
tasks = [Task(**data) for data in tasks_data]
db.bulk_save_objects(tasks)
db.commit()  # Single commit
```

### Application Optimization

**1. Use Background Tasks** (for slow operations):

```python
from fastapi import BackgroundTasks

def send_notification(user_id: int, message: str):
    # Slow operation (email, webhook, etc.)
    time.sleep(2)

@app.post("/tasks")
async def create_task(
    task: TaskCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user)
):
    task = create_task_in_db(...)

    # Send notification in background
    background_tasks.add_task(send_notification, current_user.id, "Task created")

    return task  # Return immediately
```

**2. Connection Pooling Configuration**:

```python
# database.py
engine = create_engine(
    DATABASE_URL,
    pool_size=10,          # Number of connections to maintain
    max_overflow=20,       # Additional connections if pool exhausted
    pool_timeout=30,       # Timeout waiting for connection
    pool_recycle=3600,     # Recycle connections after 1 hour
    pool_pre_ping=True     # Verify connections before use
)
```

**3. Response Compression**:

```python
from fastapi.middleware.gzip import GZipMiddleware

app.add_middleware(GZipMiddleware, minimum_size=1000)
```

### Code-Level Optimization

**1. Minimize JWT Payload**:
- Already optimized (only essential claims)
- Avoid embedding full user object

**2. Lazy Load Relationships**:
- Only load relationships when needed
- Use `include` query parameter

**3. Pagination Everywhere**:
- Always paginate list endpoints
- Default page size: 20
- Max page size: 100

---

## Scaling Strategies

### Vertical Scaling

**When to Scale Up**:
- CPU consistently > 70%
- Memory pressure
- Database connection pool exhaustion

**How to Scale Up**:
- Increase CPU cores (2 → 4 → 8)
- Increase RAM (4GB → 8GB → 16GB)
- Upgrade database instance

**Limits**:
- Single server bottleneck
- Expensive beyond a point
- No high availability

### Horizontal Scaling

**When to Scale Out**:
- Users > 100 concurrent
- Vertical scaling too expensive
- Need high availability

**Requirements**:
- Load balancer (nginx, HAProxy)
- Shared database (already supported)
- Shared cache (Redis)
- Session-less design (JWT tokens ✓)

**Architecture**:
```
[Load Balancer]
    ├─ [App Server 1]
    ├─ [App Server 2]
    ├─ [App Server 3]
    └─ [App Server N]
         ↓
    [MariaDB Master]
         ↓
    [Redis Cache]
```

### Database Scaling

**Read Replicas**:
- Separate read/write connections
- Route GET requests to replicas
- Route POST/PATCH/DELETE to master

**Sharding** (Advanced):
- Not needed for < 1M tasks
- Complex to implement
- Consider if database > 100GB

---

## Performance Testing Checklist

### Before Production

- [ ] All recommended indexes created
- [ ] Database connection pooling configured
- [ ] Slow query logging enabled
- [ ] Health check endpoint tested
- [ ] Load test with expected traffic (2x peak)
- [ ] Stress test to find breaking point
- [ ] Memory leak test (24-hour endurance)
- [ ] Response time targets met (p95 < 500ms)
- [ ] Error rate acceptable (< 1%)

### Production Monitoring

- [ ] Application metrics (Prometheus/Datadog)
- [ ] Error tracking (Sentry)
- [ ] Database monitoring
- [ ] Alerting configured
- [ ] Dashboards created
- [ ] On-call rotation defined

---

## Conclusion

### Current Performance Assessment

**System is production-ready for**:
- Small teams (10-50 users)
- Medium traffic (< 50 RPS)
- Standard response times (< 500ms p95)

**Recommended Optimizations** (Before Heavy Load):
1. Implement recommended database indexes
2. Add Redis caching for user permissions
3. Configure connection pooling
4. Set up basic monitoring

**When to Optimize Further**:
- Users > 50 concurrent
- Tasks > 10,000
- RPS > 100
- Response times degrading

### Next Steps

1. Implement high-priority indexes (30 minutes)
2. Add Prometheus metrics (1 hour)
3. Create load test suite (2 hours)
4. Set up monitoring dashboard (2 hours)
5. Run baseline performance tests
6. Document results

---

**Document Status**: Strategy Complete
**Implementation**: Optional (based on scale)
**Review Date**: After reaching 1,000 users or 10,000 tasks
