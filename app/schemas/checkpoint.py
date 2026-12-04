from pydantic import BaseModel, Field, ConfigDict, model_validator
from uuid import uuid4

from datetime import datetime

from app.schemas.enums import BatchStatus

class BatchCheckpoint(BaseModel):
    model_config = ConfigDict(extra="forbid")
    checkpoint_id: str = Field(default_factory=lambda: str(uuid4()), min_length=1)
    job_id: str = Field(min_length=1)
    batch_number: int = Field(ge=1)
    start_record: int = Field(ge=0)
    end_record: int = Field(ge=0)
    status: BatchStatus = BatchStatus.PENDING
    completed_at: datetime | None = None
    attempt_count: int = Field(default = 0, ge = 0)
    processed_records: int = Field(default=0, ge=0)
    valid_records: int = Field(default=0, ge=0)
    rejected_records: int = Field(default=0, ge=0)
    duplicate_records: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def validate_record_range(self):
        if self.end_record < self.start_record:
            raise ValueError("end_record cannot be less than start_record")
        if self.processed_records != (
            self.valid_records
            + self.rejected_records
            + self.duplicate_records
        ):
            raise ValueError(
                "processed_records must equal the sum of "
                "valid_records, rejected_records, and duplicate_records"
            )
        return self