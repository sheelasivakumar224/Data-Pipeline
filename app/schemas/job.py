from datetime import datetime
from uuid import uuid4

from pydantic import BaseModel, Field, ConfigDict

from app.schemas.enums import JobStatus

class IngestionJob(BaseModel):
    model_config = ConfigDict(extra="forbid")
    job_id: str = Field(default_factory=lambda: str(uuid4()), min_length=1)
    dataset_id: str = Field(min_length=1)
    status: JobStatus = JobStatus.PENDING
    total_records: int | None = Field(default=None, ge=0)
    processed_records: int = Field(default=0, ge=0)
    valid_records: int = Field(default=0, ge=0)
    rejected_records: int = Field(default=0, ge=0)
    duplicate_records: int = Field(default=0, ge=0)
    started_at: datetime | None = None
    completed_at: datetime | None = None