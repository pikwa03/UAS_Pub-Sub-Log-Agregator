from pydantic import BaseModel, Field, field_validator
from typing import Dict, Any
from datetime import datetime

class EventRequest(BaseModel):
    topic: str = Field(..., min_length=1, max_length=255)
    event_id: str = Field(..., min_length=1, max_length=255)
    source: str = Field(..., min_length=1, max_length=255)
    timestamp: str  # ISO8601 string
    payload: Dict[str, Any]
    
    @field_validator('timestamp')
    def validate_timestamp(cls, v):
        try:
            datetime.fromisoformat(v.replace('Z', '+00:00'))
        except ValueError:
            raise ValueError('Invalid ISO8601 timestamp')
        return v

class EventResponse(BaseModel):
    result: str  # "inserted" or "duplicate"
    event_id: str
    duplicate: bool

class StatsResponse(BaseModel):
    total_received: int
    unique_inserted: int
    duplicates_rejected: int
    duplicate_rate: float
