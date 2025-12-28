import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from database import init_db, get_db  # ✅ NO DOT!
from models import EventRequest, EventResponse, StatsResponse  # ✅ NO DOT!
from service import EventService  # ✅ NO DOT!

# Lifespan context manager untuk startup/shutdown
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await init_db()
    yield
    # Shutdown (cleanup jika perlu)

app = FastAPI(
    title="Async Log Aggregator",
    version="2.0.0",
    lifespan=lifespan
)

@app.get("/")
async def root():
    return {"message": "Async Aggregator Running", "version": "2.0.0"}

@app.post("/publish", response_model=EventResponse)
async def publish_event(
    event: EventRequest,
    db: AsyncSession = Depends(get_db)
):
    """Publish event dengan idempotent processing"""
    result = await EventService.process_event(event, db)
    return result

@app.get("/events")
async def get_events(
    topic: str = Query(None),
    limit: int = Query(50, ge=1, le=500),
    db: AsyncSession = Depends(get_db)
):
    """Get list of events"""
    events = await EventService.get_events(db, topic=topic, limit=limit)
    return {"count": len(events), "data": events}

@app.get("/stats", response_model=StatsResponse)
async def get_stats(db: AsyncSession = Depends(get_db)):
    """Get aggregator statistics"""
    return await EventService.get_stats(db)

@app.get("/health")
async def health():
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
