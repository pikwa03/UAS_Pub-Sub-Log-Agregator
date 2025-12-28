# UAS Sistem Terdistribusi: Async Log Aggregator

**Nama:** [Nama Lengkap Kamu]  
**NIM:** [NIM Kamu]  
**Mata Kuliah:** Sistem Terdistribusi  
**Semester:** [Semester] - [Tahun Ajaran]

---

## 📋 Deskripsi Project

Aplikasi **Log Aggregator** dengan idempotent processing untuk menangani duplicate events secara asynchronous menggunakan FastAPI, PostgreSQL, dan Docker. Sistem ini dirancang untuk menerima, memvalidasi, dan menyimpan events dengan jaminan **exactly-once processing** melalui database-level deduplication.

### Masalah yang Diselesaikan
- **Duplicate events** - Publisher sering mengirim event yang sama berkali-kali
- **Race conditions** - Multiple concurrent requests dengan event_id sama
- **Data consistency** - Memastikan setiap event hanya diproses sekali
- **Performance** - Async I/O untuk handle concurrent requests

---

## 🎯 Fitur Utama

### ✅ Idempotency (Deduplication)
- Database-level constraint `UNIQUE (topic, event_id)`
- SQL `ON CONFLICT DO NOTHING` untuk atomic operations
- Guarantee exactly-once processing

### ✅ Async I/O Processing
- FastAPI dengan async/await
- asyncpg untuk non-blocking database operations
- Concurrent request handling tanpa blocking

### ✅ Race Condition Proof
- Transaction isolation level: `READ_COMMITTED`
- Tested dengan 15 concurrent workers → 1 inserted, 14 rejected
- Database constraint sebagai single source of truth

### ✅ Data Persistence
- PostgreSQL dengan Docker volumes
- Data survive container restart
- Automatic schema initialization on startup

### ✅ RESTful API
- Swagger UI documentation (`/docs`)
- Health check endpoint
- Statistics & query endpoints
- Pydantic validation

### ✅ Comprehensive Testing
- 15 automated tests dengan pytest
- Test coverage: validation, idempotency, concurrency, persistence
- Async test support dengan httpx

---

## 🏗️ Arsitektur Sistem

┌─────────────────┐ HTTP POST ┌──────────────────┐
│ Publisher │─────────────────────▶│ Aggregator │
│ (Generator) │ /publish │ (FastAPI) │
│ │ │ │
│ - 800 events │ │ - Async I/O │
│ - 35% duplicate │ │ - Validation │
│ - Random timing │ │ - Deduplication │
└─────────────────┘ └────────┬─────────┘
│
│ asyncpg
│ (async SQL)
▼
┌─────────────────┐
│ PostgreSQL │
│ Database │
│ │
│ - events table │
│ - stats table │
│ - UNIQUE index │
└─────────────────┘


### Komponen
1. **Publisher Service**
   - Mengirim 800 events ke aggregator
   - 35% duplicate rate (random)
   - Simulasi real-world event stream

2. **Aggregator Service**
   - FastAPI async web server
   - Menerima events via HTTP POST
   - Validasi dengan Pydantic
   - Insert ke database dengan ON CONFLICT

3. **PostgreSQL Database**
   - Events table dengan UNIQUE constraint
   - Stats table untuk tracking
   - Docker volume untuk persistence

---

## 🛠️ Tech Stack

| Komponen | Teknologi | Versi |
|----------|-----------|-------|
| **Backend Framework** | FastAPI | 0.109.0 |
| **Web Server** | Uvicorn | 0.27.0 |
| **Database** | PostgreSQL | 16-alpine |
| **Database Driver** | asyncpg | 0.29.0 |
| **ORM** | SQLAlchemy (async) | 2.0.25 |
| **Validation** | Pydantic | 2.5.3 |
| **Testing** | Pytest + httpx | 7.4.3 |
| **Containerization** | Docker + Compose | Latest |
| **Language** | Python | 3.11-slim |

---

## 📁 Struktur Project

uas-aggregator/
├── aggregator/
│ ├── database.py # Database connection & initialization
│ ├── models.py # Pydantic models (request/response)
│ ├── service.py # Business logic (EventService)
│ ├── main.py # FastAPI application
│ ├── requirements.txt # Python dependencies
│ └── Dockerfile # Container image definition
├── publisher/
│ ├── main.py # Event generator script
│ ├── requirements.txt # Publisher dependencies
│ └── Dockerfile # Publisher container
├── tests/
│ ├── test_aggregator.py # 15 automated tests
│ └── requirements.txt # Test dependencies
├── docker-compose.yml # Multi-container orchestration
└── README.md # Documentation (this file)