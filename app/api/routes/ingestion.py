
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.ingestion.orchestrator import run_ingestion_job
from app.api.schemas.ingestion import IngestionResponse, JobStatusResponse, CheckpointResponse, RejectedRecordsResponse

from app.repositories.job_repository import get_job
from app.repositories.checkpoint_repository import get_job_checkpoints
from app.repositories.rejected_record_repository import get_rejected_records

from app.processing.progress_tracker import calculate_job_progress

MAX_UPLOAD_SIZE = 100 * 1024 * 1024  # 100 MB
UPLOAD_CHUNK_SIZE = 1024 * 1024  # 1 MB

router = APIRouter(prefix="/api/v1/ingestions", tags=["Ingestions"])


@router.post("", response_model=IngestionResponse)
def create_ingestion(file: UploadFile = File(...)):
    if not file.filename or Path(file.filename).suffix.lower() != ".jsonl":
        raise HTTPException(
            status_code=400,
            detail="Only .jsonl files are accepted",
        )

    try:
        with TemporaryDirectory(prefix="evalpipe_") as temp_dir:
            file_path = Path(temp_dir) / "uploaded_dataset.jsonl"
            total_size = 0

            with file_path.open("wb") as destination:
                while True:
                    remaining_size = MAX_UPLOAD_SIZE - total_size

                    chunk = file.file.read(
                        min(UPLOAD_CHUNK_SIZE, remaining_size + 1)
                    )

                    if not chunk:
                        break

                    total_size += len(chunk)

                    if total_size > MAX_UPLOAD_SIZE:
                        raise HTTPException(
                            status_code=413,
                            detail=f"Uploaded file exceeds the {MAX_UPLOAD_SIZE // (1024 * 1024)} MB limit",
                        )

                    destination.write(chunk)

            if total_size == 0:
                raise HTTPException(
                    status_code=400,
                    detail="Uploaded file is empty",
                )

            result = run_ingestion_job(
                file_path=file_path,
                batch_size=500,
            )

        return IngestionResponse(
            job_id=result["job_id"],
            dataset_id=result["dataset_id"],
            status=result["status"],
            total_records=result["total_records"],
            message="Dataset ingestion completed successfully",
        )

    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Dataset ingestion failed",
        )
    finally:
        file.file.close()


@router.get("/{job_id}", response_model=JobStatusResponse)
def get_ingestion_status(job_id: str):
    job = get_job(job_id)

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Ingestion job not found",
        )

    progress = calculate_job_progress(job_id)

    return JobStatusResponse(
        job_id=job["job_id"],
        dataset_id=job["dataset_id"],
        status=job["status"],
        total_records=progress["total_records"],
        processed_records=progress["processed_records"],
        valid_records=progress["valid_records"],
        rejected_records=progress["rejected_records"],
        duplicate_records=progress["duplicate_records"],
        completed_batches=progress["completed_batches"],
        started_at=job.get("started_at"),
        completed_at=job.get("completed_at"),
    )

@router.get(
    "/{job_id}/checkpoints",
    response_model=list[CheckpointResponse],
)
def get_ingestion_checkpoints(job_id: str):
    job = get_job(job_id)

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Ingestion job not found",
        )

    checkpoints = get_job_checkpoints(job_id)

    return [
        CheckpointResponse(
            batch_number=checkpoint["batch_number"],
            start_record=checkpoint["start_record"],
            end_record=checkpoint["end_record"],
            status=checkpoint["status"],
            attempt_count=checkpoint["attempt_count"],
            processed_records=checkpoint["processed_records"],
            valid_records=checkpoint["valid_records"],
            rejected_records=checkpoint["rejected_records"],
            duplicate_records=checkpoint["duplicate_records"],
            completed_at=checkpoint.get("completed_at"),
        )
        for checkpoint in checkpoints
    ]

@router.get(
    "/{job_id}/rejections",
    response_model=RejectedRecordsResponse,
)
def get_ingestion_rejections(
    job_id: str,
    offset: int = 0,
    limit: int = 100,
):
    if offset < 0:
        raise HTTPException(
            status_code=400,
            detail="Offset cannot be negative",
        )

    if limit < 1 or limit > 500:
        raise HTTPException(
            status_code=400,
            detail="Limit must be between 1 and 500",
        )

    job = get_job(job_id)

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Ingestion job not found",
        )

    result = get_rejected_records(
        job_id=job_id,
        skip=offset,
        limit=limit,
    )

    return RejectedRecordsResponse(
        total=result["total"],
        limit=limit,
        offset=offset,
        records=result["records"],
    )