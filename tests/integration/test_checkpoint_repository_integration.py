from app.repositories.checkpoint_repository import create_checkpoint, get_checkpoint, update_checkpoint_status, start_batch_attempt, get_next_batch_number

from app.schemas.checkpoint import BatchCheckpoint
from app.schemas.enums import BatchStatus

def test_checkpoint_persists_in_mongodb(test_database):
    checkpoint = BatchCheckpoint(
        job_id="integration_job_001",
        batch_number=1,
        start_record=0,
        end_record=499
    )

    create_checkpoint(checkpoint)
    stored_checkpoint = get_checkpoint("integration_job_001", 1)

    assert stored_checkpoint is not None
    assert stored_checkpoint["job_id"] == "integration_job_001"
    assert stored_checkpoint["batch_number"] == 1
    assert stored_checkpoint["status"] == "pending"
    assert stored_checkpoint["attempt_count"] == 0

def test_checkpoint_status_and_attempt_updates(test_database):
    checkpoint = BatchCheckpoint(
        job_id="integration_job_002",
        batch_number=1,
        start_record=0,
        end_record=499,
    )

    create_checkpoint(checkpoint)

    attempt_count = start_batch_attempt(
        "integration_job_002",
        1,
    )

    assert attempt_count == 1

    stored_checkpoint = get_checkpoint(
        "integration_job_002",
        1,
    )

    assert stored_checkpoint["status"] == "processing"
    assert stored_checkpoint["attempt_count"] == 1

    update_checkpoint_status(
        "integration_job_002",
        1,
        BatchStatus.COMPLETED,
    )

    stored_checkpoint = get_checkpoint(
        "integration_job_002",
        1,
    )

    assert stored_checkpoint["status"] == "completed"
    assert stored_checkpoint["completed_at"] is not None

def test_get_next_batch_after_interruption(test_database):
    job_id = "integration_job_003"

    for batch_number in range(1, 4):
        create_checkpoint(
            BatchCheckpoint(
                job_id=job_id,
                batch_number=batch_number,
                start_record=(batch_number - 1) * 500,
                end_record=batch_number * 500 - 1,
            )
        )

    update_checkpoint_status(
        job_id,
        1,
        BatchStatus.COMPLETED,
    )

    start_batch_attempt(job_id, 2)

    next_batch = get_next_batch_number(job_id)

    assert next_batch == 2