from pydantic import ValidationError

from app.schemas.checkpoint import BatchCheckpoint
from app.schemas.enums import BatchStatus

checkpoint = BatchCheckpoint(
    job_id="job_001",
    batch_number=1,   
    start_record=0,
    end_record=499)

assert checkpoint.status == BatchStatus.PENDING
print("Test 1 passed")

try:
    BatchCheckpoint(
        job_id="job_001",
        batch_number=0,
        start_record=0,
        end_record=499
    )
except ValidationError:
    print("Test 2 passed: Invalid batch number rejected")

try:
    BatchCheckpoint(
        job_id="job_001",
        batch_number=2,
        start_record=500,
        end_record=200
    )
except ValidationError:
    print("Test 3 passed: Invalid record range rejected")
