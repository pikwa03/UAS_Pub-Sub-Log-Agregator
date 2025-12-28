from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from models import EventRequest
from datetime import datetime
import json  # TAMBAHKAN INI!

class EventService:
    
    @staticmethod
    async def process_event(event: EventRequest, db: AsyncSession) -> dict:
        """
        Process event dengan idempotent insert menggunakan ON CONFLICT.
        """
        
        # Parse timestamp
        ts = datetime.fromisoformat(event.timestamp.replace('Z', '+00:00'))
        
        # Increment total received
        await db.execute(text("""
            UPDATE stats SET total_received = total_received + 1
        """))
        
        try:
            # Idempotent insert dengan ON CONFLICT
            result = await db.execute(
                text("""
                    INSERT INTO events (topic, event_id, source, payload, timestamp)
                    VALUES (:topic, :event_id, :source, CAST(:payload AS jsonb), :timestamp)
                    ON CONFLICT (topic, event_id) DO NOTHING
                    RETURNING id
                """),
                {
                    "topic": event.topic,
                    "event_id": event.event_id,
                    "source": event.source,
                    "payload": json.dumps(event.payload),  # FIX: Convert dict to JSON string
                    "timestamp": ts
                }
            )
            
            inserted_row = result.fetchone()
            
            if inserted_row:
                # New event inserted
                await db.execute(text("""
                    UPDATE stats SET unique_inserted = unique_inserted + 1
                """))
                await db.commit()
                
                print(f"✅ [INSERTED] {event.event_id}")
                return {
                    "result": "inserted",
                    "event_id": event.event_id,
                    "duplicate": False
                }
            else:
                # Duplicate detected by ON CONFLICT
                await db.execute(text("""
                    UPDATE stats SET duplicates_rejected = duplicates_rejected + 1
                """))
                await db.commit()
                
                print(f"⚠️  [DUPLICATE] {event.event_id}")
                return {
                    "result": "duplicate",
                    "event_id": event.event_id,
                    "duplicate": True
                }
        
        except Exception as e:
            await db.rollback()
            print(f"❌ [ERROR] {e}")
            raise
    
    @staticmethod
    async def get_events(db: AsyncSession, topic: str = None, limit: int = 50):
        """Get events from database"""
        if topic:
            query = text("""
                SELECT topic, event_id, source, payload, timestamp, created_at
                FROM events
                WHERE topic = :topic
                ORDER BY created_at DESC
                LIMIT :limit
            """)
            result = await db.execute(query, {"topic": topic, "limit": limit})
        else:
            query = text("""
                SELECT topic, event_id, source, payload, timestamp, created_at
                FROM events
                ORDER BY created_at DESC
                LIMIT :limit
            """)
            result = await db.execute(query, {"limit": limit})
        
        rows = result.fetchall()
        return [dict(row._mapping) for row in rows]
    
    @staticmethod
    async def get_stats(db: AsyncSession):
        """Get statistics"""
        result = await db.execute(text("SELECT * FROM stats LIMIT 1"))
        row = result.fetchone()
        
        if row:
            stats = dict(row._mapping)
            total = stats['total_received']
            dup = stats['duplicates_rejected']
            stats['duplicate_rate'] = round(dup / total * 100, 2) if total > 0 else 0.0
            return stats
        
        return {
            "total_received": 0,
            "unique_inserted": 0,
            "duplicates_rejected": 0,
            "duplicate_rate": 0.0
        }
