
import pytest
from pydantic import ValidationError

from app.schemas.checkpoint import BatchCheckpoint


def test_checkpoint_accepts_valid_statistics():
    checkpoint = BatchCheckpoint(
        job_id="job_001",
        batch_number=1,
        start_record=0,
        end_record=499,
        processed_records=500,
        valid_records=420,
        rejected_records=60,
        duplicate_records=20,
    )

    assert checkpoint.processed_records == 500


def test_checkpoint_rejects_inconsistent_statistics():
    with pytest.raises(ValidationError):
        BatchCheckpoint(
            job_id="job_002",
            batch_number=1,
            start_record=0,
            end_record=499,
            processed_records=500,
            valid_records=420,
            rejected_records=60,
            duplicate_records=10,
        )


def test_checkpoint_accepts_zero_statistics():
    checkpoint = BatchCheckpoint(
        job_id="job_003",
        batch_number=1,
        start_record=0,
        end_record=499,
    )

    assert checkpoint.processed_records == 0
    assert checkpoint.valid_records == 0
    assert checkpoint.rejected_records == 0
    assert checkpoint.duplicate_records == 0
