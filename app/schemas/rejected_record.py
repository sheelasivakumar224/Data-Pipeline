from pydantic import BaseModel, Field, ConfigDict
from uuid import uuid4

from datetime import datetime, timezone

class RejectedRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")
    rejected_record_id: str = Field(default_factory=lambda: str(uuid4()), min_length=1)
    dataset_id: str = Field(min_length=1)
    job_id: str = Field(min_length=1)
    record_number: int = Field(ge=0)
    raw_data: dict | str
    rejection_reasons: list[str] = Field(min_length=1)
    rejected_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))