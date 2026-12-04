
import hashlib
from pathlib import Path

from app.schemas.enums import BatchStatus, JobStatus
from app.schemas.dataset import Dataset
from app.schemas.job import IngestionJob
from app.schemas.checkpoint import BatchCheckpoint

from app.repositories.checkpoint_repository import create_checkpoint, get_job_checkpoints
from app.repositories.dataset_repository import create_dataset, get_dataset
from app.repositories.job_repository import create_job, set_job_progress, get_job, update_job_status

from app.processing.progress_tracker import calculate_job_progress

from app.ingestion.processing import process_dataset
from app.processing.batch_coordinator import process_batch
from app.processing.batch_processor import create_batches

def calculate_file_checksum(file_path: Path) -> str:
    sha256 = hashlib.sha256()

    with file_path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            sha256.update(chunk)

    return sha256.hexdigest()

def count_file_records(file_path: Path) -> int:
    with file_path.open("rb") as file:
        return sum(1 for _ in file)


def create_job_checkpoints(
    job_id: str,
    total_records: int,
    batch_size: int = 500,
) -> int:
    if batch_size <= 0:
        raise ValueError("batch_size must be greater than zero")

    if total_records < 0:
        raise ValueError("total_records cannot be negative")

    if total_records == 0:
        return 0

    total_batches = (
        total_records + batch_size - 1
    ) // batch_size

    for batch_number in range(1, total_batches + 1):
        start_record = (batch_number - 1) * batch_size
        end_record = min(
            start_record + batch_size - 1,
            total_records - 1,
        )

        checkpoint = BatchCheckpoint(
            job_id=job_id,
            batch_number=batch_number,
            start_record=start_record,
            end_record=end_record,
        )

        create_checkpoint(checkpoint)

    return total_batches


def validate_checkpoint_layout(
    job_id: str,
    total_records: int,
    batch_size: int,
) -> None:
    if batch_size <= 0:
        raise ValueError("batch_size must be greater than zero")

    checkpoints = get_job_checkpoints(job_id)

    expected_batches = (
        total_records + batch_size - 1
    ) // batch_size

    if len(checkpoints) != expected_batches:
        raise ValueError(
            "Checkpoint count does not match the dataset "
            "and configured batch size."
        )

    for batch_number, checkpoint in enumerate(
        checkpoints,
        start=1,
    ):
        expected_start = (batch_number - 1) * batch_size
        expected_end = min(
            expected_start + batch_size - 1,
            total_records - 1,
        )

        if (
            checkpoint["batch_number"] != batch_number
            or checkpoint["start_record"] != expected_start
            or checkpoint["end_record"] != expected_end
        ):
            raise ValueError(
                "Checkpoint layout mismatch. "
                "The original batch size or dataset boundaries "
                "may have changed."
            )


def register_dataset(file_path: Path) -> Dataset:
    if not file_path.exists():
        raise FileNotFoundError(
            f"Dataset file not found: {file_path}"
        )

    if not file_path.is_file():
        raise ValueError(
            f"Dataset path is not a file: {file_path}"
        )

    dataset = Dataset(
        file_name=file_path.name,
        file_path=str(file_path.resolve()),
        checksum=calculate_file_checksum(file_path),
        file_size=file_path.stat().st_size,
    )

    return create_dataset(dataset)


def create_ingestion_job(dataset_id: str) -> IngestionJob:
    job = IngestionJob(
        dataset_id=dataset_id,
    )

    return create_job(job)


def sync_job_progress(job_id: str) -> dict:
    progress = calculate_job_progress(job_id)

    set_job_progress(
        job_id=job_id,
        total_records=progress["total_records"],
        processed_records=progress["processed_records"],
        valid_records=progress["valid_records"],
        rejected_records=progress["rejected_records"],
        duplicate_records=progress["duplicate_records"],
    )

    return progress


def verify_dataset_identity(
    dataset_id: str,
    file_path: Path,
) -> dict:
    stored_dataset = get_dataset(dataset_id)

    if stored_dataset is None:
        raise ValueError(f"Dataset not found: {dataset_id}")

    current_checksum = calculate_file_checksum(file_path)
    current_file_size = file_path.stat().st_size

    if current_checksum != stored_dataset["checksum"]:
        raise ValueError(
            "Dataset checksum mismatch. "
            "The file has changed since registration."
        )

    if current_file_size != stored_dataset["file_size"]:
        raise ValueError(
            "Dataset file size mismatch."
        )

    return stored_dataset


def process_dataset_batches(
    file_path: Path,
    dataset_id: str,
    job_id: str,
    batch_size: int = 500,
) -> dict:
    outcomes = process_dataset(
        file_path=file_path,
        dataset_id=dataset_id,
        job_id=job_id,
    )

    batches = create_batches(
        records=outcomes,
        batch_size=batch_size,
    )

    processed_batches = 0
    total_persistence_time = 0.0

    for batch_number, batch in enumerate(batches, start=1):
        batch_result = process_batch(
            job_id=job_id,
            batch_number=batch_number,
            outcomes=batch,
        )

        total_persistence_time += batch_result.get(
            "persistence_time_seconds", 0.0
        )

        sync_job_progress(job_id)
        processed_batches += 1

    return {
        "job_id": job_id,
        "processed_batches": processed_batches,
        "total_persistence_time_seconds": round(
            total_persistence_time, 4
        ),
        **sync_job_progress(job_id),
    }


def run_ingestion_job(
    file_path: Path,
    job_id: str | None = None,
    batch_size: int = 500,
) -> dict:
    if batch_size <= 0:
        raise ValueError("batch_size must be greater than zero")

    file_path = Path(file_path)

    if job_id is None:
        # New ingestion
        dataset = register_dataset(file_path)
        job = create_ingestion_job(dataset.dataset_id)

        total_records = count_file_records(file_path)

        job_collection = get_job(job.job_id)
        if job_collection is None:
            raise RuntimeError("Failed to create ingestion job")

        update_job_status(job.job_id, JobStatus.PROCESSING)

        create_job_checkpoints(
            job_id=job.job_id,
            total_records=total_records,
            batch_size=batch_size,
        )

        dataset_id = dataset.dataset_id

    else:
        # Resume existing ingestion
        job = get_job(job_id)

        if job is None:
            raise ValueError(f"Job not found: {job_id}")

        dataset_id = job["dataset_id"]

        verify_dataset_identity(dataset_id, file_path)

        total_records = count_file_records(file_path)

        validate_checkpoint_layout(
            job_id=job_id,
            total_records=total_records,
            batch_size=batch_size,
        )

        update_job_status(job_id, JobStatus.PROCESSING)

    try:
        result = process_dataset_batches(
            file_path=file_path,
            dataset_id=dataset_id,
            job_id=job.job_id if job_id is None else job_id,
            batch_size=batch_size,
        )

        progress = sync_job_progress(
            job.job_id if job_id is None else job_id
        )

        verify_all_batches_completed(
            job.job_id if job_id is None else job_id
        )

        update_job_status(
            job.job_id if job_id is None else job_id,
            JobStatus.COMPLETED,
        )

        return {
            "job_id": job.job_id if job_id is None else job_id,
            "dataset_id": dataset_id,
            "status": JobStatus.COMPLETED.value,
            **result,
            **progress,
        }

    except Exception:
        # Preserve checkpoint states for a future resume.
        # The job remains PROCESSING unless a permanent
        # batch failure has been recorded.
        checkpoints = get_job_checkpoints(
            job.job_id if job_id is None else job_id
        )

        if any(
            checkpoint["status"] == BatchStatus.FAILED.value
            for checkpoint in checkpoints
        ):
            update_job_status(
                job.job_id if job_id is None else job_id,
                JobStatus.FAILED,
            )

        raise


def verify_all_batches_completed(job_id: str) -> None:
    checkpoints = get_job_checkpoints(job_id)

    incomplete_checkpoints = [
        checkpoint["batch_number"]
        for checkpoint in checkpoints
        if checkpoint["status"] != BatchStatus.COMPLETED.value
    ]

    if incomplete_checkpoints:
        raise RuntimeError(
            f"Cannot complete job. Incomplete batches: "
            f"{incomplete_checkpoints}"
        )
