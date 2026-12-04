
import hashlib

import pytest

from app.ingestion.orchestrator import (
    register_dataset,
    create_ingestion_job,
    count_file_records, create_job_checkpoints, sync_job_progress, verify_dataset_identity, process_dataset_batches, run_ingestion_job, validate_checkpoint_layout, verify_all_batches_completed
)

from app.repositories.dataset_repository import get_dataset, create_dataset
from app.repositories.job_repository import get_job, create_job
from app.repositories.checkpoint_repository import get_job_checkpoints, create_checkpoint, update_checkpoint_status

from app.schemas.enums import JobStatus, BatchStatus
from app.schemas.checkpoint import BatchCheckpoint
from app.schemas.job import IngestionJob
from app.schemas.dataset import Dataset

def test_register_dataset(test_database, tmp_path):
    file_path = tmp_path / "test_dataset.jsonl"
    content = '{"sample_id": "eval_001"}\n'
    file_path.write_text(content, encoding="utf-8")

    dataset = register_dataset(file_path)

    file_bytes = file_path.read_bytes()

    expected_checksum = hashlib.sha256(
        file_bytes
    ).hexdigest()

    stored_dataset = get_dataset(dataset.dataset_id)

    assert stored_dataset is not None
    assert dataset.file_name == "test_dataset.jsonl"
    assert dataset.checksum == expected_checksum
    assert dataset.file_size == len(file_bytes)
    assert stored_dataset["checksum"] == expected_checksum


def test_register_dataset_rejects_missing_file(tmp_path):
    file_path = tmp_path / "missing.jsonl"

    with pytest.raises(FileNotFoundError):
        register_dataset(file_path)


def test_register_dataset_rejects_directory(tmp_path):
    directory_path = tmp_path / "dataset_folder"
    directory_path.mkdir()

    with pytest.raises(ValueError):
        register_dataset(directory_path)


def test_create_ingestion_job(test_database):
    dataset_id = "test_dataset_001"

    job = create_ingestion_job(dataset_id)

    stored_job = get_job(job.job_id)

    assert stored_job is not None
    assert stored_job["job_id"] == job.job_id
    assert stored_job["dataset_id"] == dataset_id
    assert stored_job["status"] == JobStatus.PENDING.value
    assert stored_job["processed_records"] == 0

def test_count_file_records(tmp_path):
    file_path = tmp_path / "test_dataset.jsonl"

    content = (
        '{"sample_id": "eval_001"}\n'
        '{"sample_id": "eval_002"}\n'
        'malformed json\n'
        '{"sample_id": "eval_004"}\n'
    )

    file_path.write_text(content, encoding="utf-8")

    assert count_file_records(file_path) == 4


def test_count_empty_file(tmp_path):
    file_path = tmp_path / "empty.jsonl"
    file_path.write_text("", encoding="utf-8")

    assert count_file_records(file_path) == 0

def test_create_job_checkpoints(test_database):
    job_id = "checkpoint_job_001"

    total_batches = create_job_checkpoints(
        job_id=job_id,
        total_records=1200,
        batch_size=500,
    )

    checkpoints = get_job_checkpoints(job_id)

    assert total_batches == 3
    assert len(checkpoints) == 3

    assert checkpoints[0]["start_record"] == 0
    assert checkpoints[0]["end_record"] == 499

    assert checkpoints[1]["start_record"] == 500
    assert checkpoints[1]["end_record"] == 999

    assert checkpoints[2]["start_record"] == 1000
    assert checkpoints[2]["end_record"] == 1199


def test_create_checkpoints_for_empty_dataset():
    total_batches = create_job_checkpoints(
        job_id="empty_job_001",
        total_records=0,
    )

    assert total_batches == 0


def test_create_checkpoints_rejects_invalid_batch_size():
    with pytest.raises(ValueError):
        create_job_checkpoints(
            job_id="invalid_job_001",
            total_records=1000,
            batch_size=0,
        )


def test_sync_job_progress(test_database):
    job = IngestionJob(dataset_id="dataset_001")
    create_job(job)

    checkpoint = BatchCheckpoint(
        job_id=job.job_id,
        batch_number=1,
        start_record=0,
        end_record=499,
        processed_records=500,
        valid_records=420,
        rejected_records=60,
        duplicate_records=20,
    )

    create_checkpoint(checkpoint)

    update_checkpoint_status(
        job_id=job.job_id,
        batch_number=1,
        status=BatchStatus.COMPLETED,
        processed_records=500,
        valid_records=420,
        rejected_records=60,
        duplicate_records=20,
    )

    progress = sync_job_progress(job.job_id)
    stored_job = get_job(job.job_id)

    assert progress["processed_records"] == 500
    assert progress["completed_batches"] == 1

    assert stored_job["processed_records"] == 500
    assert stored_job["valid_records"] == 420
    assert stored_job["rejected_records"] == 60
    assert stored_job["duplicate_records"] == 20


def test_verify_dataset_identity(test_database, tmp_path):
    file_path = tmp_path / "dataset.jsonl"
    content = '{"sample_id": "eval_001"}\n'
    file_path.write_text(content, encoding="utf-8")

    dataset = register_dataset(file_path)

    stored_dataset = verify_dataset_identity(
        dataset.dataset_id,
        file_path,
    )

    assert stored_dataset["dataset_id"] == dataset.dataset_id


def test_verify_dataset_identity_rejects_modified_file(
    test_database,
    tmp_path,
):
    file_path = tmp_path / "dataset.jsonl"
    file_path.write_text('{"sample_id": "eval_001"}\n', encoding="utf-8")

    dataset = register_dataset(file_path)

    file_path.write_text('{"sample_id": "eval_002"}\n', encoding="utf-8")

    with pytest.raises(ValueError, match="checksum mismatch"):
        verify_dataset_identity(dataset.dataset_id, file_path)


def test_verify_dataset_identity_rejects_unknown_dataset(
    test_database,
    tmp_path,
):
    file_path = tmp_path / "dataset.jsonl"
    file_path.write_text('{"sample_id": "eval_001"}\n', encoding="utf-8")

    with pytest.raises(ValueError, match="Dataset not found"):
        verify_dataset_identity("unknown_dataset", file_path)


def test_process_dataset_batches(test_database, tmp_path):
    file_path = tmp_path / "small_dataset.jsonl"

    records = [
        {
            "sample_id": "eval_001",
            "prompt": "What is Python?",
            "response": "Python is a programming language.",
            "reference": "Python is a high-level language.",
            "evaluator_label": "good",
            "model_name": "model_a",
            "model_version": "v1",
        },
        {
            "sample_id": "eval_002",
            "prompt": "What is SQL?",
            "response": "SQL is used to query databases.",
            "reference": "SQL is a database query language.",
            "evaluator_label": "good",
            "model_name": "model_a",
            "model_version": "v1",
        },
    ]

    import json

    with file_path.open("w", encoding="utf-8") as file:
        for record in records:
            file.write(json.dumps(record) + "\n")

    dataset = register_dataset(file_path)
    job = create_ingestion_job(dataset.dataset_id)

    create_job_checkpoints(
        job_id=job.job_id,
        total_records=2,
        batch_size=2,
    )

    result = process_dataset_batches(
        file_path=file_path,
        dataset_id=dataset.dataset_id,
        job_id=job.job_id,
        batch_size=2,
    )

    stored_records = test_database["evaluation_records"].count_documents(
        {"dataset_id": dataset.dataset_id}
    )

    assert result["processed_batches"] == 1
    assert result["processed_records"] == 2
    assert result["valid_records"] == 2
    assert result["rejected_records"] == 0
    assert stored_records == 2


def test_replay_skips_completed_batches(test_database, tmp_path):
    import json

    file_path = tmp_path / "replay_dataset.jsonl"

    records = []

    for index in range(4):
        records.append({
            "sample_id": f"eval_{index}",
            "prompt": f"Question {index}",
            "response": f"Answer {index}",
            "reference": None,
            "evaluator_label": "good",
            "model_name": "model_a",
            "model_version": "v1",
        })

    with file_path.open("w", encoding="utf-8") as file:
        for record in records:
            file.write(json.dumps(record) + "\n")

    dataset = register_dataset(file_path)
    job = create_ingestion_job(dataset.dataset_id)

    create_job_checkpoints(
        job_id=job.job_id,
        total_records=4,
        batch_size=2,
    )

    first_run = process_dataset_batches(
        file_path=file_path,
        dataset_id=dataset.dataset_id,
        job_id=job.job_id,
        batch_size=2,
    )

    assert first_run["processed_records"] == 4

    second_run = process_dataset_batches(
        file_path=file_path,
        dataset_id=dataset.dataset_id,
        job_id=job.job_id,
        batch_size=2,
    )

    stored_count = test_database["evaluation_records"].count_documents(
        {"dataset_id": dataset.dataset_id}
    )

    assert second_run["processed_batches"] == 2
    assert second_run["processed_records"] == 4
    assert stored_count == 4


def test_resume_after_interruption(
    test_database,
    tmp_path,
    monkeypatch,
):
    import json
    import app.ingestion.orchestrator as orchestrator

    file_path = tmp_path / "interrupted_dataset.jsonl"

    records = [
        {
            "sample_id": f"eval_{index}",
            "prompt": f"Question {index}",
            "response": f"Answer {index}",
            "reference": None,
            "evaluator_label": "good",
            "model_name": "model_a",
            "model_version": "v1",
        }
        for index in range(4)
    ]

    with file_path.open("w", encoding="utf-8") as file:
        for record in records:
            file.write(json.dumps(record) + "\n")

    dataset = register_dataset(file_path)
    job = create_ingestion_job(dataset.dataset_id)

    create_job_checkpoints(
        job_id=job.job_id,
        total_records=4,
        batch_size=2,
    )

    original_process_batch = orchestrator.process_batch

    def interrupt_before_second_batch(
        job_id,
        batch_number,
        outcomes,
    ):
        if batch_number == 2:
            raise RuntimeError("Simulated interruption")

        return original_process_batch(
            job_id,
            batch_number,
            outcomes,
        )

    monkeypatch.setattr(
        orchestrator,
        "process_batch",
        interrupt_before_second_batch,
    )

    with pytest.raises(RuntimeError, match="Simulated interruption"):
        orchestrator.process_dataset_batches(
            file_path,
            dataset.dataset_id,
            job.job_id,
            batch_size=2,
        )

    # Restore the real batch coordinator.
    monkeypatch.setattr(
        orchestrator,
        "process_batch",
        original_process_batch,
    )

    result = orchestrator.process_dataset_batches(
        file_path,
        dataset.dataset_id,
        job.job_id,
        batch_size=2,
    )

    stored_count = test_database["evaluation_records"].count_documents(
        {"dataset_id": dataset.dataset_id}
    )

    assert result["processed_records"] == 4
    assert result["completed_batches"] == 2
    assert stored_count == 4


def test_run_ingestion_job_creates_and_completes_job(
    test_database,
    tmp_path,
):
    import json

    file_path = tmp_path / "complete_dataset.jsonl"

    records = [
        {
            "sample_id": f"eval_{index}",
            "prompt": f"Question {index}",
            "response": f"Answer {index}",
            "reference": None,
            "evaluator_label": "good",
            "model_name": "model_a",
            "model_version": "v1",
        }
        for index in range(5)
    ]

    with file_path.open("w", encoding="utf-8") as file:
        for record in records:
            file.write(json.dumps(record) + "\n")

    result = run_ingestion_job(
        file_path=file_path,
        batch_size=2,
    )

    stored_job = get_job(result["job_id"])
    stored_dataset = get_dataset(result["dataset_id"])

    checkpoints = get_job_checkpoints(result["job_id"])

    assert stored_job is not None
    assert stored_dataset is not None

    assert result["status"] == "completed"
    assert stored_job["status"] == "completed"

    assert result["processed_records"] == 5
    assert result["valid_records"] == 5
    assert result["rejected_records"] == 0

    assert len(checkpoints) == 3
    assert all(
        checkpoint["status"] == "completed"
        for checkpoint in checkpoints
    )

    stored_count = test_database["evaluation_records"].count_documents(
        {"dataset_id": result["dataset_id"]}
    )

    assert stored_count == 5


def test_run_ingestion_job_resumes_existing_job(
    test_database,
    tmp_path,
    monkeypatch,
):
    import json
    import app.ingestion.orchestrator as orchestrator

    file_path = tmp_path / "resume_dataset.jsonl"

    records = [
        {
            "sample_id": f"eval_{index}",
            "prompt": f"Question {index}",
            "response": f"Answer {index}",
            "reference": None,
            "evaluator_label": "good",
            "model_name": "model_a",
            "model_version": "v1",
        }
        for index in range(4)
    ]

    with file_path.open("w", encoding="utf-8") as file:
        for record in records:
            file.write(json.dumps(record) + "\n")

    dataset = register_dataset(file_path)
    job = create_ingestion_job(dataset.dataset_id)

    create_job_checkpoints(
        job_id=job.job_id,
        total_records=4,
        batch_size=2,
    )

    original_process_batch = orchestrator.process_batch

    def interrupt_before_second_batch(
        job_id,
        batch_number,
        outcomes,
    ):
        if batch_number == 2:
            raise RuntimeError("Simulated interruption")

        return original_process_batch(
            job_id,
            batch_number,
            outcomes,
        )

    monkeypatch.setattr(
        orchestrator,
        "process_batch",
        interrupt_before_second_batch,
    )

    with pytest.raises(RuntimeError, match="Simulated interruption"):
        orchestrator.run_ingestion_job(
            file_path=file_path,
            job_id=job.job_id,
            batch_size=2,
        )

    monkeypatch.setattr(
        orchestrator,
        "process_batch",
        original_process_batch,
    )

    result = orchestrator.run_ingestion_job(
        file_path=file_path,
        job_id=job.job_id,
        batch_size=2,
    )

    stored_job = get_job(job.job_id)

    stored_count = test_database["evaluation_records"].count_documents(
        {"dataset_id": dataset.dataset_id}
    )

    assert result["status"] == "completed"
    assert stored_job["status"] == "completed"
    assert result["processed_records"] == 4
    assert result["completed_batches"] == 2
    assert stored_count == 4


def test_validate_checkpoint_layout_rejects_changed_batch_size(
    test_database,
):
    job_id = "batch_size_validation_001"

    create_job_checkpoints(
        job_id=job_id,
        total_records=1000,
        batch_size=500,
    )

    with pytest.raises(ValueError, match="Checkpoint count does not match"):
        validate_checkpoint_layout(
            job_id=job_id,
            total_records=1000,
            batch_size=300,
        )


def test_validate_checkpoint_layout_accepts_original_batch_size(
    test_database,
):
    job_id = "batch_size_validation_002"

    create_job_checkpoints(
        job_id=job_id,
        total_records=1200,
        batch_size=500,
    )

    validate_checkpoint_layout(
        job_id=job_id,
        total_records=1200,
        batch_size=500,
    )


def test_verify_all_batches_completed_rejects_incomplete_batches(
    test_database,
):
    job_id = "completion_validation_001"

    create_job_checkpoints(
        job_id=job_id,
        total_records=1000,
        batch_size=500,
    )

    with pytest.raises(
        RuntimeError,
        match="Incomplete batches",
    ):
        verify_all_batches_completed(job_id)
