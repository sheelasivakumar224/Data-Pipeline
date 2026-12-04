import pytest
from pymongo.errors import AutoReconnect

import app.processing.batch_coordinator as coordinator

from app.processing.batch_coordinator import process_batch, save_evaluation_records

from app.repositories.checkpoint_repository import get_checkpoint, create_checkpoint
from app.repositories.evaluation_record_repository import get_evaluation_record_collection
from app.repositories.rejected_record_repository import get_rejected_record_collection, save_rejected_records

from app.schemas.checkpoint import BatchCheckpoint
from app.schemas.evaluation_record import EvaluationRecord
from app.schemas.rejected_record import RejectedRecord

def create_rejected_record(job_id, dataset_id, record_number):
    return RejectedRecord(
        dataset_id=dataset_id,
        job_id=job_id,
        record_number=record_number,
        raw_data={
            "sample_id": f"invalid_sample_{record_number}",
            "prompt": "",
        },
        rejection_reasons=["prompt: String should have at least 1 character"],
    )


def test_batch_coordinator_persists_batch_and_checkpoint(test_database):

    job_id = "integration_job_004"
    dataset_id = "integration_dataset_004"

    checkpoint = BatchCheckpoint(
        job_id=job_id,
        batch_number=1,
        start_record=0,
        end_record=1,
    )

    create_checkpoint(checkpoint)

    records = [
        EvaluationRecord(
            dataset_id=dataset_id,
            sample_id="sample_001",
            prompt="What is Python?",
            response="Python is a programming language.",
            evaluator_label="good",
            model_name="model_a",
            model_version="v1",
        ),
        EvaluationRecord(
            dataset_id=dataset_id,
            sample_id="sample_002",
            prompt="What is SQL?",
            response="SQL is a database query language.",
            evaluator_label="good",
            model_name="model_a",
            model_version="v1",
        ),
    ]

    result = process_batch(
        job_id=job_id,
        batch_number=1,
        records=records,
    )

    # Verify coordinator result
    assert result["status"] == "completed"
    assert result["inserted_count"] == 2

    # Verify records were persisted
    collection = get_evaluation_record_collection()

    assert collection.count_documents(
        {"dataset_id": dataset_id}
    ) == 2

    # Verify checkpoint was completed
    stored_checkpoint = get_checkpoint(job_id, 1)

    assert stored_checkpoint["status"] == "completed"
    assert stored_checkpoint["attempt_count"] == 1
    assert stored_checkpoint["completed_at"] is not None

def test_batch_coordinator_recovers_after_interruption(test_database):
    job_id = "integration_job_005"
    dataset_id = "integration_dataset_005"

    create_checkpoint(
        BatchCheckpoint(
            job_id=job_id,
            batch_number=1,
            start_record=0,
            end_record=2,
            status="processing",
            attempt_count=1,
        )
    )

    valid_record = EvaluationRecord(
        dataset_id=dataset_id,
        sample_id="sample_001",
        prompt="What is Python?",
        response="Python is a programming language.",
        evaluator_label="good",
        model_name="model_a",
        model_version="v1",
    )

    rejected_record = create_rejected_record(
        job_id,
        dataset_id,
        2,
    )

    outcomes = [
        (valid_record, None),
        (None, rejected_record),
    ]

    # Simulate interruption after valid records are saved,
    # but before rejected records can be saved.
    original_save_rejected = coordinator.save_rejected_records

    def fail_rejected_save(records):
        raise AutoReconnect("Simulated connection interruption")

    from app.repositories.evaluation_record_repository import (
        get_evaluation_record_collection,
    )

    valid_collection = get_evaluation_record_collection()

    rejected_collection = get_rejected_record_collection()

    coordinator.save_evaluation_records([valid_record])

    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setattr(
            coordinator,
            "save_rejected_records",
            fail_rejected_save,
        )
        monkeypatch.setattr(coordinator.time, "sleep", lambda _: None)

        with pytest.raises(AutoReconnect):
            process_batch(job_id, 1, outcomes)

    # Valid write succeeded, rejected write did not.
    assert valid_collection.count_documents(
        {"dataset_id": dataset_id}
    ) == 1

    assert rejected_collection.count_documents(
        {"job_id": job_id}
    ) == 0

    stored_checkpoint = get_checkpoint(job_id, 1)

    assert stored_checkpoint["status"] == "processing"
    assert stored_checkpoint["attempt_count"] == 3

    # Restore normal repository behavior and recover.
    result = process_batch(job_id, 1, outcomes)

    assert result["status"] == "completed"
    assert result["recovered"] is True
    assert result["valid_inserted_count"] == 0
    assert result["rejected_inserted_count"] == 1

    assert valid_collection.count_documents(
        {"dataset_id": dataset_id}
    ) == 1

    assert rejected_collection.count_documents(
        {"job_id": job_id}
    ) == 1

    stored_checkpoint = get_checkpoint(job_id, 1)

    assert stored_checkpoint["status"] == "completed"
    assert stored_checkpoint["attempt_count"] == 3

def test_batch_coordinator_recovers_after_retry_exhaustion(
    test_database,
    monkeypatch,
):
    job_id = "integration_job_006"
    dataset_id = "integration_dataset_006"

    create_checkpoint(
        BatchCheckpoint(
            job_id=job_id,
            batch_number=1,
            start_record=0,
            end_record=1,
        )
    )

    valid_record = EvaluationRecord(
        dataset_id=dataset_id,
        sample_id="sample_001",
        prompt="What is Python?",
        response="Python is a programming language.",
        evaluator_label="good",
        model_name="model_a",
        model_version="v1",
    )

    rejected_record = create_rejected_record(
        job_id,
        dataset_id,
        2,
    )

    outcomes = [
        (valid_record, None),
        (None, rejected_record),
    ]

    original_save_records = coordinator.save_evaluation_records

    def save_then_raise(records):
        original_save_records(records)
        raise AutoReconnect("Simulated connection interruption")

    monkeypatch.setattr(
        coordinator,
        "save_evaluation_records",
        save_then_raise,
    )

    monkeypatch.setattr(coordinator.time, "sleep", lambda _: None)

    # All three attempts fail after the valid write.
    with pytest.raises(AutoReconnect):
        process_batch(job_id, 1, outcomes)

    stored_checkpoint = get_checkpoint(job_id, 1)

    assert stored_checkpoint["status"] == "processing"
    assert stored_checkpoint["attempt_count"] == 3

    valid_collection = get_evaluation_record_collection()
    rejected_collection = get_rejected_record_collection()

    assert valid_collection.count_documents(
        {"dataset_id": dataset_id}
    ) == 1

    assert rejected_collection.count_documents(
        {"job_id": job_id}
    ) == 0

    # Restore the original repository operation.
    monkeypatch.setattr(
        coordinator,
        "save_evaluation_records",
        original_save_records,
    )

    # Recovery should safely repeat both writes.
    result = process_batch(job_id, 1, outcomes)

    assert result["status"] == "completed"
    assert result["recovered"] is True
    assert result["valid_inserted_count"] == 0
    assert result["rejected_inserted_count"] == 1

    assert valid_collection.count_documents(
        {"dataset_id": dataset_id}
    ) == 1

    assert rejected_collection.count_documents(
        {"job_id": job_id}
    ) == 1

    stored_checkpoint = get_checkpoint(job_id, 1)

    assert stored_checkpoint["status"] == "completed"
    assert stored_checkpoint["attempt_count"] == 3
    assert stored_checkpoint["completed_at"] is not None

def test_batch_coordinator_persists_batch_and_checkpoint(test_database):
    job_id = "integration_job_004"
    dataset_id = "integration_dataset_004"

    create_checkpoint(
        BatchCheckpoint(
            job_id=job_id,
            batch_number=1,
            start_record=0,
            end_record=2,
        )
    )

    valid_record_1 = EvaluationRecord(
        dataset_id=dataset_id,
        sample_id="sample_001",
        prompt="What is Python?",
        response="Python is a programming language.",
        evaluator_label="good",
        model_name="model_a",
        model_version="v1",
    )

    valid_record_2 = EvaluationRecord(
        dataset_id=dataset_id,
        sample_id="sample_002",
        prompt="What is SQL?",
        response="SQL is a database query language.",
        evaluator_label="good",
        model_name="model_a",
        model_version="v1",
    )

    rejected_record = create_rejected_record(
        job_id,
        dataset_id,
        3,
    )

    outcomes = [
        (valid_record_1, None),
        (valid_record_2, None),
        (None, rejected_record),
        (None, None),
    ]

    result = process_batch(
        job_id=job_id,
        batch_number=1,
        outcomes=outcomes,
    )

    assert result["status"] == "completed"
    assert result["processed_count"] == 4
    assert result["valid_count"] == 2
    assert result["rejected_count"] == 1
    assert result["duplicate_count"] == 1
    assert result["valid_inserted_count"] == 2
    assert result["rejected_inserted_count"] == 1

    # Verify valid records
    valid_collection = get_evaluation_record_collection()

    assert valid_collection.count_documents(
        {"dataset_id": dataset_id}
    ) == 2

    # Verify rejected records
    rejected_collection = get_rejected_record_collection()

    assert rejected_collection.count_documents(
        {"job_id": job_id}
    ) == 1

    # Verify checkpoint
    stored_checkpoint = get_checkpoint(job_id, 1)

    assert stored_checkpoint["status"] == "completed"
    assert stored_checkpoint["attempt_count"] == 1
    assert stored_checkpoint["completed_at"] is not None