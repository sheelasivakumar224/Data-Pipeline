from app.database.connection import get_database
from app.schemas.checkpoint import BatchCheckpoint
from app.schemas.enums import BatchStatus

from datetime import datetime, timezone

from pymongo import ReturnDocument

def get_checkpoint_collection():
    database = get_database()
    collection = database["batch_checkpoints"]

    collection.create_index(
        [("job_id", 1), ("batch_number", 1)],
        unique=True,
        name="unique_job_batch"
    )

    return collection

def create_checkpoint(checkpoint: BatchCheckpoint):
    collection = get_checkpoint_collection()
    checkpoint_data = checkpoint.model_dump(mode="python")
    collection.insert_one(checkpoint_data)
    return checkpoint

def update_checkpoint_status(
    job_id: str,
    batch_number: int,
    status: BatchStatus,
    processed_records: int | None = None,
    valid_records: int | None = None,
    rejected_records: int | None = None,
    duplicate_records: int | None = None,
):
    collection = get_checkpoint_collection()

    update_fields = {
        "status": status.value
    }

    if status == BatchStatus.COMPLETED:
        update_fields["completed_at"] = datetime.now(timezone.utc)

    elif status == BatchStatus.FAILED:
        update_fields["completed_at"] = None

    statistics = {
        "processed_records": processed_records,
        "valid_records": valid_records,
        "rejected_records": rejected_records,
        "duplicate_records": duplicate_records,
    }

    for field, value in statistics.items():
        if value is not None:
            update_fields[field] = value

    result = collection.update_one(
        {
            "job_id": job_id,
            "batch_number": batch_number
        },
        {
            "$set": update_fields
        }
    )

    if result.matched_count == 0:
        raise ValueError(
            f"Checkpoint not found: {job_id}, batch {batch_number}"
        )

def get_job_checkpoints(job_id: str):
    collection = get_checkpoint_collection()

    return list(
        collection.find(
            {"job_id": job_id}
        ).sort("batch_number", 1)
    )


def get_next_batch_number(job_id: str) -> int:
    checkpoints = get_job_checkpoints(job_id)

    for checkpoint in checkpoints:
        if checkpoint["status"] != BatchStatus.COMPLETED.value:
            return checkpoint["batch_number"]

    return len(checkpoints) + 1

def start_batch_attempt(job_id: str, batch_number: int) -> int:
    collection = get_checkpoint_collection()

    checkpoint = collection.find_one_and_update({
        "job_id": job_id,
        "batch_number": batch_number
    },
    {
        "$inc": {"attempt_count" : 1}, # MongoDB increments the value automatically
        "$set": {
            "status": BatchStatus.PROCESSING.value,
            "completed_at": None
        }
    },
    return_document=ReturnDocument.AFTER)

    if checkpoint is None:
        raise ValueError(f"Checkpoint not found: {job_id}, batch {batch_number}")

    return checkpoint["attempt_count"]

def get_checkpoint(job_id: str, batch_number: int):
    collection = get_checkpoint_collection()
    return collection.find_one({
        "job_id": job_id,
        "batch_number": batch_number
    })