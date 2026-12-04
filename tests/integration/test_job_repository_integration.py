from app.repositories.job_repository import create_job, get_job, update_job_progress, update_job_status, set_job_progress

from app.schemas.job import IngestionJob
from app.schemas.enums import JobStatus

def test_create_and_retrieve_job(test_database):
    job = IngestionJob(
        dataset_id="dataset_001",
    )

    created_job = create_job(job)

    stored_job = get_job(created_job.job_id)

    assert stored_job is not None
    assert stored_job["job_id"] == created_job.job_id
    assert stored_job["dataset_id"] == "dataset_001"
    assert stored_job["status"] == JobStatus.PENDING.value

def test_update_job_status(test_database):
    job = IngestionJob(
        dataset_id="dataset_002",
    )

    create_job(job)

    update_job_status(
        job.job_id,
        JobStatus.PROCESSING,
    )

    stored_job = get_job(job.job_id)

    assert stored_job["status"] == JobStatus.PROCESSING.value
    assert stored_job["started_at"] is not None

    update_job_status(
        job.job_id,
        JobStatus.COMPLETED,
    )

    stored_job = get_job(job.job_id)

    assert stored_job["status"] == JobStatus.COMPLETED.value
    assert stored_job["completed_at"] is not None

def test_update_job_progress(test_database):
    job = IngestionJob(
        dataset_id="dataset_003",
    )

    create_job(job)

    update_job_progress(
        job_id=job.job_id,
        processed_records=500,
        valid_records=420,
        rejected_records=80,
    )

    stored_job = get_job(job.job_id)

    assert stored_job["processed_records"] == 500
    assert stored_job["valid_records"] == 420
    assert stored_job["rejected_records"] == 80


def test_job_progress_accumulates(test_database):
    job = IngestionJob(
        dataset_id="dataset_004",
    )

    create_job(job)

    update_job_progress(job.job_id, 100, 80, 20)
    update_job_progress(job.job_id, 200, 170, 30)

    stored_job = get_job(job.job_id)

    assert stored_job["processed_records"] == 300
    assert stored_job["valid_records"] == 250
    assert stored_job["rejected_records"] == 50


def test_set_job_progress_overwrites_existing_values(test_database):
    job = IngestionJob(dataset_id="dataset_001")
    create_job(job)

    set_job_progress(
        job_id=job.job_id,
        total_records=500,
        processed_records=500,
        valid_records=420,
        rejected_records=60,
        duplicate_records=20,
    )

    # Apply the same snapshot again.
    set_job_progress(
        job_id=job.job_id,
        total_records=500,
        processed_records=500,
        valid_records=420,
        rejected_records=60,
        duplicate_records=20,
    )

    stored_job = get_job(job.job_id)

    assert stored_job["processed_records"] == 500
    assert stored_job["valid_records"] == 420
    assert stored_job["rejected_records"] == 60
    assert stored_job["duplicate_records"] == 20
