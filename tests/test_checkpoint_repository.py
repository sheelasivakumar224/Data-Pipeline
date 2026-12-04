
from app.database.connection import (
    connect_to_database,
    close_database_connection,
    get_database
)
from app.repositories.checkpoint_repository import get_checkpoint_collection, create_checkpoint, update_checkpoint_status, get_job_checkpoints, get_next_batch_number, start_batch_attempt


from app.schemas.checkpoint import BatchCheckpoint
from app.schemas.enums import BatchStatus

import pytest
from pydantic import ValidationError

def test_checkpoint_unique_index():
    connect_to_database()

    try:
        collection = get_checkpoint_collection()

        indexes = list(collection.list_indexes())

        unique_index = next(
            index for index in indexes
            if index["name"] == "unique_job_batch"
        )

        assert unique_index["unique"] is True
        assert unique_index["key"] == {
            "job_id": 1,
            "batch_number": 1
        }

    finally:
        close_database_connection()

def test_create_checkpoint():
    connect_to_database()

    checkpoint = BatchCheckpoint(
        job_id="test_job_001",
        batch_number=1,
        start_record=0,
        end_record=499
    )

    try:
        result = create_checkpoint(checkpoint)

        saved_checkpoint = get_database()["batch_checkpoints"].find_one(
            {"job_id": "test_job_001", "batch_number": 1}
        )

        assert result.checkpoint_id == saved_checkpoint["checkpoint_id"]
        assert saved_checkpoint["status"] == "pending"
        assert saved_checkpoint["start_record"] == 0
        assert saved_checkpoint["end_record"] == 499

    finally:
        get_database()["batch_checkpoints"].delete_many(
            {"job_id": "test_job_001"}
        )
        close_database_connection()

def test_update_checkpoint_status():
    connect_to_database()

    checkpoint = BatchCheckpoint(
        job_id="test_job_002",
        batch_number=1,
        start_record=0,
        end_record=499
    )

    try:
        create_checkpoint(checkpoint)

        update_checkpoint_status(
            job_id="test_job_002",
            batch_number=1,
            status=BatchStatus.COMPLETED
        )

        saved_checkpoint = get_database()["batch_checkpoints"].find_one(
            {"job_id": "test_job_002", "batch_number": 1}
        )

        assert saved_checkpoint["status"] == "completed"
        assert saved_checkpoint["completed_at"] is not None

    finally:
        get_database()["batch_checkpoints"].delete_many(
            {"job_id": "test_job_002"}
        )
        close_database_connection()

def test_get_job_checkpoints():
    connect_to_database()

    try:
        create_checkpoint(BatchCheckpoint(
            job_id="test_job_003",
            batch_number=2,
            start_record=500,
            end_record=999
        ))

        create_checkpoint(BatchCheckpoint(
            job_id="test_job_003",
            batch_number=1,
            start_record=0,
            end_record=499
        ))

        checkpoints = get_job_checkpoints("test_job_003")

        assert len(checkpoints) == 2
        assert checkpoints[0]["batch_number"] == 1
        assert checkpoints[1]["batch_number"] == 2

    finally:
        get_database()["batch_checkpoints"].delete_many(
            {"job_id": "test_job_003"}
        )
        close_database_connection()


def test_get_next_batch_number():
    connect_to_database()

    try:
        create_checkpoint(BatchCheckpoint(
            job_id="test_job_004",
            batch_number=1,
            start_record=0,
            end_record=499
        ))

        create_checkpoint(BatchCheckpoint(
            job_id="test_job_004",
            batch_number=2,
            start_record=500,
            end_record=999
        ))

        update_checkpoint_status(
            "test_job_004", 1, BatchStatus.COMPLETED
        )

        update_checkpoint_status(
            "test_job_004", 2, BatchStatus.FAILED
        )

        assert get_next_batch_number("test_job_004") == 2

    finally:
        get_database()["batch_checkpoints"].delete_many(
            {"job_id": "test_job_004"}
        )
        close_database_connection()

def test_checkpoint_attempt_count_defaults_to_zero():
    checkpoint = BatchCheckpoint(
        job_id="test_job_attempt_001",
        batch_number=1,
        start_record=0,
        end_record=499,
    )

    assert checkpoint.attempt_count == 0


def test_checkpoint_accepts_custom_attempt_count():
    checkpoint = BatchCheckpoint(
        job_id="test_job_attempt_002",
        batch_number=1,
        start_record=0,
        end_record=499,
        attempt_count=2,
    )

    assert checkpoint.attempt_count == 2


def test_checkpoint_rejects_negative_attempt_count():
    with pytest.raises(ValidationError):
        BatchCheckpoint(
            job_id="test_job_attempt_003",
            batch_number=1,
            start_record=0,
            end_record=499,
            attempt_count=-1,
        )


def test_start_batch_attempt_increments_count():
    connect_to_database()

    job_id = "test_job_attempt_005"

    try:
        create_checkpoint(
            BatchCheckpoint(
                job_id=job_id,
                batch_number=1,
                start_record=0,
                end_record=499,
            )
        )

        first_attempt = start_batch_attempt(job_id, 1)
        second_attempt = start_batch_attempt(job_id, 1)
        third_attempt = start_batch_attempt(job_id, 1)

        assert first_attempt == 1
        assert second_attempt == 2
        assert third_attempt == 3

        checkpoints = get_job_checkpoints(job_id)

        assert checkpoints[0]["attempt_count"] == 3
        assert checkpoints[0]["status"] == BatchStatus.PROCESSING.value

    finally:
        get_database()["batch_checkpoints"].delete_many(
            {"job_id": job_id}
        )
        close_database_connection()


def test_start_batch_attempt_rejects_missing_checkpoint():
    connect_to_database()

    try:
        with pytest.raises(ValueError, match="Checkpoint not found"):
            start_batch_attempt("missing_job", 1)

    finally:
        close_database_connection()
