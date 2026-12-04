from app.processing.retry_handler import MAX_RETRIES, calculate_retry_delay

from app.repositories.checkpoint_repository import start_batch_attempt, update_checkpoint_status, get_checkpoint

from app.repositories.evaluation_record_repository import save_evaluation_records

from app.schemas.enums import BatchStatus
from app.schemas.evaluation_record import EvaluationRecord
from app.schemas.rejected_record import RejectedRecord

from pymongo.errors import AutoReconnect, NetworkTimeout

import time
from time import perf_counter

from app.repositories.evaluation_record_repository import save_evaluation_records
from app.repositories.rejected_record_repository import save_rejected_records

def persist_batch_outcomes(outcomes):
    valid_records = [
        valid_record
        for valid_record, rejected_record in outcomes
        if valid_record is not None
    ]

    rejected_records = [
        rejected_record
        for valid_record, rejected_record in outcomes
        if rejected_record is not None
    ]

    duplicate_count = sum(
        1
        for valid_record, rejected_record in outcomes
        if valid_record is None and rejected_record is None
    )

    valid_result = save_evaluation_records(valid_records)
    rejected_result = save_rejected_records(rejected_records)

    return {
        "processed_count": len(outcomes),
        "valid_count": len(valid_records),
        "rejected_count": len(rejected_records),
        "duplicate_count": duplicate_count,
        "valid_inserted_count": valid_result["inserted_count"],
        "rejected_inserted_count": rejected_result["inserted_count"],
    }

def process_batch(
    job_id: str,
    batch_number: int,
    outcomes: list[
        tuple[EvaluationRecord | None, RejectedRecord | None]
    ],
):
    checkpoint = get_checkpoint(job_id, batch_number)

    if checkpoint is None:
        raise ValueError(
            f"Checkpoint not found: {job_id}, batch {batch_number}"
        )

    if checkpoint["status"] == BatchStatus.COMPLETED.value:
        return {
            "job_id": job_id,
            "batch_number": batch_number,
            "status": BatchStatus.COMPLETED.value,
            "attempt_count": checkpoint["attempt_count"],
        }

    attempt_count = checkpoint["attempt_count"]

    if checkpoint["status"] == BatchStatus.FAILED.value:
        raise RuntimeError(
            "Batch has permanently failed. Manual intervention is required."
        )

    if attempt_count >= MAX_RETRIES:
        if checkpoint["status"] != BatchStatus.PROCESSING.value:
            raise RuntimeError(
                "Maximum retry attempts already exhausted"
            )

        try:
            persistence_start = perf_counter()
            result = persist_batch_outcomes(outcomes)
            persistence_time = perf_counter() - persistence_start
            result["persistence_time_seconds"] = round(
                persistence_time, 4
)

        except (
            ConnectionError,
            TimeoutError,
            AutoReconnect,
            NetworkTimeout,
        ):
            raise

        except Exception:
            update_checkpoint_status(
                job_id,
                batch_number,
                BatchStatus.FAILED,
            )
            raise

        update_checkpoint_status(
            job_id=job_id,
            batch_number=batch_number,
            status=BatchStatus.COMPLETED,
            processed_records=result["processed_count"],
            valid_records=result["valid_count"],
            rejected_records=result["rejected_count"],
            duplicate_records=result["duplicate_count"],
        )

        return {
            "job_id": job_id,
            "batch_number": batch_number,
            "status": BatchStatus.COMPLETED.value,
            "attempt_count": attempt_count,
            "recovered": True,
            **result,
        }

    while attempt_count < MAX_RETRIES:
        attempt_count = start_batch_attempt(
            job_id,
            batch_number,
        )

        try:
            persistence_start = perf_counter()
            result = persist_batch_outcomes(outcomes)
            persistence_time = perf_counter() - persistence_start
            result["persistence_time_seconds"] = round(
                persistence_time, 4
)

        except (
            ConnectionError,
            TimeoutError,
            AutoReconnect,
            NetworkTimeout,
        ):
            if attempt_count == MAX_RETRIES:
                raise

            delay = calculate_retry_delay(attempt_count)
            time.sleep(delay)
            continue

        except Exception:
            update_checkpoint_status(
                job_id,
                batch_number,
                BatchStatus.FAILED,
            )
            raise

        update_checkpoint_status(
            job_id=job_id,
            batch_number=batch_number,
            status=BatchStatus.COMPLETED,
            processed_records=result["processed_count"],
            valid_records=result["valid_count"],
            rejected_records=result["rejected_count"],
            duplicate_records=result["duplicate_count"],
        )

        return {
            "job_id": job_id,
            "batch_number": batch_number,
            "status": BatchStatus.COMPLETED.value,
            "attempt_count": attempt_count,
            **result,
        }

    raise RuntimeError("Batch processing ended unexpectedly")