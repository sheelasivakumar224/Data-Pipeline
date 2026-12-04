from datetime import datetime, timezone

from app.database.connection import get_database

from app.schemas.job import IngestionJob
from app.schemas.enums import JobStatus

def get_job_collection():
    database = get_database()
    collection = database["ingestion_jobs"]

    collection.create_index(
        "job_id",
        unique=True,
        name="unique_job_id",
    )

    return collection

def create_job(job: IngestionJob):
    collection = get_job_collection()
    job_data = job.model_dump(mode="python")
    collection.insert_one(job_data)
    return job

def get_job(job_id: str):
    collection = get_job_collection()

    return collection.find_one({"job_id": job_id})

def update_job_status(job_id: str, status: JobStatus):
    collection = get_job_collection()

    update_fields = {"status": status.value}

    if status == JobStatus.PROCESSING:
        update_fields["started_at"] = datetime.now(timezone.utc)

    elif status in (JobStatus.COMPLETED, JobStatus.FAILED):
        update_fields["completed_at"] = datetime.now(timezone.utc)

    result = collection.update_one(
        {"job_id": job_id},
        {"$set": update_fields},
    )

    if result.matched_count == 0:
        raise ValueError(f"Job not found: {job_id}")


def update_job_progress(
    job_id: str,
    processed_records: int,
    valid_records: int,
    rejected_records: int,
):
    collection = get_job_collection()

    result = collection.update_one(
        {"job_id": job_id},
        {
            "$inc": {
                "processed_records": processed_records,
                "valid_records": valid_records,
                "rejected_records": rejected_records,
            }
        },
    )

    if result.matched_count == 0:
        raise ValueError(f"Job not found: {job_id}")


def set_job_progress(
    job_id: str,
    total_records: int,
    processed_records: int,
    valid_records: int,
    rejected_records: int,
    duplicate_records: int,
):
    collection = get_job_collection()

    result = collection.update_one(
        {"job_id": job_id},
        {
            "$set": {
                "total_records": total_records,
                "processed_records": processed_records,
                "valid_records": valid_records,
                "rejected_records": rejected_records,
                "duplicate_records": duplicate_records,
            }
        },
    )

    if result.matched_count == 0:
        raise ValueError(f"Job not found: {job_id}")
