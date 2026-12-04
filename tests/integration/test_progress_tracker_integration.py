from app.processing.progress_tracker import calculate_job_progress
from app.repositories.checkpoint_repository import create_checkpoint, update_checkpoint_status

from app.schemas.checkpoint import BatchCheckpoint
from app.schemas.enums import BatchStatus

def create_test_checkpoint(
    job_id,
    batch_number,
    start,
    end,
    processed=0,
    valid=0,
    rejected=0,
    duplicates=0,
):
    checkpoint = BatchCheckpoint(
        job_id=job_id,
        batch_number=batch_number,
        start_record=start,
        end_record=end,
        processed_records=processed,
        valid_records=valid,
        rejected_records=rejected,
        duplicate_records=duplicates,
    )

    create_checkpoint(checkpoint)
    return checkpoint

def test_progress_counts_only_completed_batches(test_database):
    job_id = "progress_job_001"

    create_test_checkpoint(
        job_id, 1, 0, 499,
        processed=500,
        valid=420,
        rejected=60,
        duplicates=20,
    )

    create_test_checkpoint(
        job_id, 2, 500, 999,
        processed=500,
        valid=450,
        rejected=40,
        duplicates=10,
    )

    create_test_checkpoint(
        job_id, 3, 1000, 1499,
    )

    update_checkpoint_status(job_id, 1, BatchStatus.COMPLETED)
    update_checkpoint_status(job_id, 2, BatchStatus.COMPLETED)
    update_checkpoint_status(job_id, 3, BatchStatus.PROCESSING)

    progress = calculate_job_progress(job_id)

    assert progress["processed_records"] == 1000
    assert progress["valid_records"] == 870
    assert progress["rejected_records"] == 100
    assert progress["duplicate_records"] == 30
    assert progress["completed_batches"] == 2

    assert (
        progress["processed_records"]
        == progress["valid_records"]
        + progress["rejected_records"]
        + progress["duplicate_records"]
    )


def test_progress_is_zero_when_no_batches_are_completed(test_database):
    job_id = "progress_job_002"

    create_test_checkpoint(job_id, 1, 0, 499)
    create_test_checkpoint(job_id, 2, 500, 999)

    progress = calculate_job_progress(job_id)

    assert progress["processed_records"] == 0
    assert progress["completed_batches"] == 0


def test_progress_is_reproducible(test_database):
    job_id = "progress_job_003"

    create_test_checkpoint(job_id, 1, 0, 499)
    update_checkpoint_status(job_id, 1, BatchStatus.COMPLETED)

    first_result = calculate_job_progress(job_id)
    second_result = calculate_job_progress(job_id)

    assert first_result == second_result
