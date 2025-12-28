import os
import time
import random
import hashlib
from datetime import datetime, timezone
import requests

TARGET_URL = os.getenv("TARGET_URL", "http://aggregator:8080/publish")
EVENTS_COUNT = int(os.getenv("EVENTS_COUNT", "500"))
DUPLICATE_RATE = float(os.getenv("DUPLICATE_RATE", "0.35"))  # 35%

topics = ["sensor.temperature", "user.action", "payment.transaction", "system.alert"]
sources = ["iot-device-01", "web-frontend", "mobile-app", "backend-service"]

sent_events = []

def generate_event_id(base_string: str = None):
    """Generate event ID dari timestamp + hash (BERBEDA dari UUID)"""
    if base_string:
        return base_string
    
    # Timestamp-based ID
    ts = datetime.now(timezone.utc).isoformat()
    hash_obj = hashlib.md5(f"{ts}-{random.random()}".encode())
    return f"evt-{hash_obj.hexdigest()[:16]}"

def create_event(event_id: str = None):
    """Create event payload"""
    return {
        "topic": random.choice(topics),
        "event_id": event_id or generate_event_id(),
        "source": random.choice(sources),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "payload": {
            "value": random.randint(10, 100),
            "metadata": f"test-{random.randint(1, 1000)}"
        }
    }

def main():
    print(f"🚀 Publisher v2.0 Starting...")
    print(f"   Target: {TARGET_URL}")
    print(f"   Total: {EVENTS_COUNT} events")
    print(f"   Duplicate Rate: {DUPLICATE_RATE * 100}%\n")
    
    time.sleep(8)  # Wait for aggregator
    
    for i in range(EVENTS_COUNT):
        # Decide: duplicate or new?
        if sent_events and random.random() < DUPLICATE_RATE:
            # Send duplicate
            original_id = random.choice(sent_events)
            event = create_event(event_id=original_id)
            event_type = "DUPLICATE"
        else:
            # Send new event
            event = create_event()
            sent_events.append(event["event_id"])
            event_type = "NEW"
            
            # Keep list size manageable
            if len(sent_events) > 200:
                sent_events.pop(0)
        
        try:
            response = requests.post(TARGET_URL, json=event, timeout=5)
            resp_data = response.json()
            
            print(f"[{i+1}/{EVENTS_COUNT}] {event_type:9} | ID: {event['event_id'][:16]}... | "
                  f"Status: {response.status_code} | Result: {resp_data.get('result', 'N/A')}")
        
        except Exception as e:
            print(f"[{i+1}/{EVENTS_COUNT}] ERROR: {e}")
        
        time.sleep(0.02)  # 20ms delay
    
    print("\n✅ Publishing completed!")
    
    # Get final stats
    try:
        stats_resp = requests.get(TARGET_URL.replace('/publish', '/stats'))
        stats = stats_resp.json()
        print("\n📊 Final Statistics:")
        print(f"   Total Received: {stats['total_received']}")
        print(f"   Unique Inserted: {stats['unique_inserted']}")
        print(f"   Duplicates Rejected: {stats['duplicates_rejected']}")
        print(f"   Duplicate Rate: {stats['duplicate_rate']}%")
    except:
        print("Failed to fetch stats")

if __name__ == "__main__":
    main()
