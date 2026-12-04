
from datetime import datetime

from pydantic import BaseModel, Field


class IngestionResponse(BaseModel):
    job_id: str
    dataset_id: str
    status: str
    total_records: int = Field(ge=0)
    message: str


class JobStatusResponse(BaseModel):
    job_id: str
    dataset_id: str
    status: str
    total_records: int = Field(ge=0)
    processed_records: int = Field(ge=0)
    valid_records: int = Field(ge=0)
    rejected_records: int = Field(ge=0)
    duplicate_records: int = Field(ge=0)
    completed_batches: int = Field(ge=0)
    started_at: datetime | None = None
    completed_at: datetime | None = None


class CheckpointResponse(BaseModel):
    batch_number: int
    start_record: int
    end_record: int
    status: str
    attempt_count: int
    processed_records: int
    valid_records: int
    rejected_records: int
    duplicate_records: int
    completed_at: datetime | None = None


class RejectedRecordResponse(BaseModel):
    record_number: int
    raw_data: dict | str
    rejection_reasons: list[str]

class RejectedRecordsResponse(BaseModel):
    total: int = Field(ge=0)
    limit: int = Field(ge=1)
    offset: int = Field(ge=0)
    records: list[RejectedRecordResponse]