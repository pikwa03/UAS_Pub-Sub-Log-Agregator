import pytest
import httpx
import asyncio
from datetime import datetime
import time

BASE_URL = "http://localhost:8080"

# ============================================
# BASIC HEALTH & ENDPOINTS (Test 01-03)
# ============================================

@pytest.mark.asyncio
async def test_01_health_check():
    """Test health endpoint"""
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/health")
        assert response.status_code == 200

@pytest.mark.asyncio
async def test_02_root_endpoint():
    """Test root endpoint returns app info"""
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data

@pytest.mark.asyncio
async def test_03_endpoint_not_found():
    """Test 404 for invalid endpoint"""
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/invalid-endpoint")
        assert response.status_code == 404

# ============================================
# SCHEMA VALIDATION (Test 04-06)
# ============================================

@pytest.mark.asyncio
async def test_04_validation_empty_payload():
    """Test validation error untuk empty JSON"""
    async with httpx.AsyncClient() as client:
        response = await client.post(f"{BASE_URL}/publish", json={})
        assert response.status_code == 422

@pytest.mark.asyncio
async def test_05_validation_missing_event_id():
    """Test validation error saat event_id hilang"""
    payload = {
        "topic": "test.validation",
        # event_id missing!
        "source": "pytest",
        "timestamp": datetime.now().isoformat(),
        "payload": {}
    }
    async with httpx.AsyncClient() as client:
        response = await client.post(f"{BASE_URL}/publish", json=payload)
        assert response.status_code == 422

@pytest.mark.asyncio
async def test_06_validation_invalid_timestamp():
    """Test validation error untuk timestamp invalid"""
    payload = {
        "topic": "test.validation",
        "event_id": f"test-{datetime.now().timestamp()}",
        "source": "pytest",
        "timestamp": "not-a-valid-timestamp",
        "payload": {}
    }
    async with httpx.AsyncClient() as client:
        response = await client.post(f"{BASE_URL}/publish", json=payload)
        assert response.status_code == 422

# ============================================
# IDEMPOTENCY & DEDUPLICATION (Test 07-09)
# ============================================

@pytest.mark.asyncio
async def test_07_publish_new_event():
    """Test publish event baru berhasil"""
    payload = {
        "topic": "test.new",
        "event_id": f"new-{datetime.now().timestamp()}",
        "source": "pytest",
        "timestamp": datetime.now().isoformat(),
        "payload": {"test": "data"}
    }
    
    async with httpx.AsyncClient() as client:
        response = await client.post(f"{BASE_URL}/publish", json=payload)
        data = response.json()
        
        assert response.status_code == 200
        assert data["result"] == "inserted"
        assert data["duplicate"] == False

@pytest.mark.asyncio
async def test_08_idempotency_duplicate_rejection():
    """Test duplicate event ditolak (idempotency)"""
    event_id = f"dup-{datetime.now().timestamp()}"
    payload = {
        "topic": "test.dedup",
        "event_id": event_id,
        "source": "pytest",
        "timestamp": datetime.now().isoformat(),
        "payload": {}
    }
    
    async with httpx.AsyncClient() as client:
        # Kirim pertama - harus inserted
        resp1 = await client.post(f"{BASE_URL}/publish", json=payload)
        assert resp1.json()["result"] == "inserted"
        
        # Kirim kedua (duplicate) - harus ditolak
        resp2 = await client.post(f"{BASE_URL}/publish", json=payload)
        data2 = resp2.json()
        assert data2["result"] == "duplicate"
        assert data2["duplicate"] == True

@pytest.mark.asyncio
async def test_09_spam_protection():
    """Test spam same event 30 kali - hanya 1 yang masuk"""
    event_id = f"spam-{datetime.now().timestamp()}"
    payload = {
        "topic": "test.spam",
        "event_id": event_id,
        "source": "pytest",
        "timestamp": datetime.now().isoformat(),
        "payload": {}
    }
    
    results = []
    async with httpx.AsyncClient() as client:
        for _ in range(30):
            response = await client.post(f"{BASE_URL}/publish", json=payload)
            results.append(response.json())
    
    inserted = sum(1 for r in results if r["result"] == "inserted")
    duplicates = sum(1 for r in results if r["result"] == "duplicate")
    
    assert inserted == 1
    assert duplicates == 29

# ============================================
# CONCURRENCY & RACE CONDITIONS (Test 10-11)
# ============================================

@pytest.mark.asyncio
async def test_10_concurrent_race_condition():
    """Test 15 concurrent workers - hanya 1 yang berhasil insert"""
    event_id = f"concurrent-{datetime.now().timestamp()}"
    
    async def send_event(client, worker_id):
        payload = {
            "topic": "test.concurrent",
            "event_id": event_id,
            "source": f"worker-{worker_id}",
            "timestamp": datetime.now().isoformat(),
            "payload": {"worker": worker_id}
        }
        response = await client.post(f"{BASE_URL}/publish", json=payload, timeout=10.0)
        return response.json()
    
    async with httpx.AsyncClient() as client:
        tasks = [send_event(client, i) for i in range(15)]
        results = await asyncio.gather(*tasks)
    
    inserted = sum(1 for r in results if r["result"] == "inserted")
    duplicates = sum(1 for r in results if r["result"] == "duplicate")
    
    assert inserted == 1
    assert duplicates == 14
    print(f"\n✅ Concurrency Test PASSED: 1 inserted, 14 blocked")

@pytest.mark.asyncio
async def test_11_high_concurrency_stress():
    """Test 50 concurrent requests dengan event berbeda"""
    async def send_unique_event(client, idx):
        payload = {
            "topic": "stress.concurrent",
            "event_id": f"stress-{idx}-{datetime.now().timestamp()}",
            "source": "pytest",
            "timestamp": datetime.now().isoformat(),
            "payload": {"index": idx}
        }
        return await client.post(f"{BASE_URL}/publish", json=payload, timeout=10.0)
    
    async with httpx.AsyncClient() as client:
        tasks = [send_unique_event(client, i) for i in range(50)]
        responses = await asyncio.gather(*tasks)
    
    success = sum(1 for r in responses if r.status_code == 200)
    assert success >= 48
    print(f"\n✅ Stress Test: {success}/50 successful")

# ============================================
# STATS & QUERIES (Test 12-13)
# ============================================

@pytest.mark.asyncio
async def test_12_stats_consistency():
    """Test stats calculation konsisten"""
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/stats")
        stats = response.json()
        
        assert response.status_code == 200
        assert "total_received" in stats
        assert "unique_inserted" in stats
        assert "duplicates_rejected" in stats
        
        # Consistency check
        total = stats["total_received"]
        unique = stats["unique_inserted"]
        dups = stats["duplicates_rejected"]
        
        assert total == unique + dups
        print(f"\n📊 Stats: Total={total}, Unique={unique}, Dups={dups}")

@pytest.mark.asyncio
async def test_13_get_events_with_filter():
    """Test get events dengan filter topic"""
    unique_topic = f"filter-{datetime.now().timestamp()}"
    
    # Kirim 2 events dengan topic yang sama
    async with httpx.AsyncClient() as client:
        for i in range(2):
            payload = {
                "topic": unique_topic,
                "event_id": f"evt-{i}-{datetime.now().timestamp()}",
                "source": "pytest",
                "timestamp": datetime.now().isoformat(),
                "payload": {}
            }
            await client.post(f"{BASE_URL}/publish", json=payload)
        
        # Query dengan filter
        response = await client.get(f"{BASE_URL}/events?topic={unique_topic}&limit=10")
        data = response.json()
        
        assert response.status_code == 200
        assert data["count"] >= 2
        assert all(e["topic"] == unique_topic for e in data["data"])

# ============================================
# PERFORMANCE & PERSISTENCE (Test 14-15)
# ============================================

@pytest.mark.asyncio
async def test_14_performance_latency():
    """Test latency untuk 50 sequential requests"""
    start_time = time.time()
    
    async with httpx.AsyncClient() as client:
        for i in range(50):
            payload = {
                "topic": "perf.test",
                "event_id": f"perf-{i}-{datetime.now().timestamp()}",
                "source": "pytest",
                "timestamp": datetime.now().isoformat(),
                "payload": {"iteration": i}
            }
            response = await client.post(f"{BASE_URL}/publish", json=payload, timeout=5.0)
            assert response.status_code == 200
    
    duration = time.time() - start_time
    avg_latency = (duration / 50) * 1000
    
    print(f"\n⚡ Performance: 50 events in {duration:.2f}s (avg: {avg_latency:.2f}ms/event)")
    assert duration < 8.0

@pytest.mark.asyncio
async def test_15_persistence_check():
    """Test persistence - data harus tersimpan di database"""
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/stats")
        stats = response.json()
        
        # Harus ada data dari tests sebelumnya
        assert stats["unique_inserted"] > 30
        print(f"\n💾 Persistence: {stats['unique_inserted']} events in database")

# ============================================
# PYTEST MAIN
# ============================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--asyncio-mode=auto", "-s"])
