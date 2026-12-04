from unittest.mock import patch
import unittest

from app.processing.batch_coordinator import process_batch
from app.processing.retry_handler import MAX_RETRIES

from app.schemas.evaluation_record import EvaluationRecord
from app.schemas.enums import BatchStatus

from app.repositories.rejected_record_repository import save_rejected_records

from pymongo.errors import AutoReconnect

import pytest

def create_record(index):
    return EvaluationRecord(
        dataset_id="dataset_001",
        sample_id=f"sample_{index}",
        prompt=f"Question {index}",
        response=f"Answer {index}",
        reference=None,
        evaluator_label="good",
        model_name="model_a",
        model_version="v1",
    )

@patch("app.processing.batch_coordinator.update_checkpoint_status")
@patch("app.processing.batch_coordinator.save_rejected_records")
@patch("app.processing.batch_coordinator.save_evaluation_records")
@patch("app.processing.batch_coordinator.start_batch_attempt")
@patch("app.processing.batch_coordinator.get_checkpoint")
def test_process_batch_success(
    mock_get_checkpoint,
    mock_start_attempt,
    mock_save_records,
    mock_save_rejected,
    mock_update_status,
):
    mock_get_checkpoint.return_value = {
        "job_id": "test_job_001",
        "batch_number": 1,
        "status": BatchStatus.PENDING.value,
        "attempt_count": 0,
    }

    mock_start_attempt.return_value = 1

    mock_save_records.return_value = {
        "inserted_count": 2,
        "matched_count": 0,
    }

    mock_save_rejected.return_value = {
        "inserted_count": 0,
        "matched_count": 0,
    }

    outcomes = [
        (create_record(1), None),
        (create_record(2), None),
    ]

    result = process_batch(
        job_id="test_job_001",
        batch_number=1,
        outcomes=outcomes,
    )

    assert result["status"] == BatchStatus.COMPLETED.value
    assert result["attempt_count"] == 1
    assert result["processed_count"] == 2
    assert result["valid_count"] == 2
    assert result["rejected_count"] == 0
    assert result["duplicate_count"] == 0
    assert result["valid_inserted_count"] == 2
    assert result["rejected_inserted_count"] == 0

    mock_start_attempt.assert_called_once_with("test_job_001", 1)
    mock_save_records.assert_called_once()
    mock_save_rejected.assert_called_once_with([])
    mock_update_status.assert_called_once_with(
        job_id="test_job_001",
        batch_number=1,
        status=BatchStatus.COMPLETED,
        processed_records=2,
        valid_records=2,
        rejected_records=0,
        duplicate_records=0
    )

@patch("app.processing.batch_coordinator.time.sleep")
@patch("app.processing.batch_coordinator.update_checkpoint_status")
@patch("app.processing.batch_coordinator.save_evaluation_records")
@patch("app.processing.batch_coordinator.start_batch_attempt")
@patch("app.processing.batch_coordinator.get_checkpoint")
def test_process_batch_retries_after_temporary_failure(
    mock_get_checkpoint,
    mock_start_attempt,
    mock_save_records,
    mock_update_status,
    mock_sleep
):
    mock_get_checkpoint.return_value = {
        "job_id": "test_job_002",
        "batch_number": 1,
        "status": BatchStatus.PENDING.value,
        "attempt_count": 0,
    }

    mock_start_attempt.side_effect = [1, 2]

    mock_save_records.side_effect = [
        AutoReconnect("Temporary MongoDB failure"),
        {
            "inserted_count": 2,
            "matched_count": 0,
        },
    ]

    result = process_batch(
        job_id="test_job_002",
        batch_number=1,
        outcomes=[(create_record(1), None), (create_record(2), None)],
    )

    assert result["status"] == BatchStatus.COMPLETED.value
    assert result["attempt_count"] == 2

    assert mock_start_attempt.call_count == 2
    assert mock_save_records.call_count == 2

    mock_update_status.assert_called_once_with(
        job_id="test_job_002",
        batch_number=1,
        status=BatchStatus.COMPLETED,
        processed_records=2,
        valid_records=2,
        rejected_records=0,
        duplicate_records=0
    )
    mock_sleep.assert_called_once_with(2) 

@patch("app.processing.batch_coordinator.time.sleep")
@patch("app.processing.batch_coordinator.update_checkpoint_status")
@patch("app.processing.batch_coordinator.save_evaluation_records")
@patch("app.processing.batch_coordinator.start_batch_attempt")
@patch("app.processing.batch_coordinator.get_checkpoint")
def test_process_batch_fails_after_max_retries(
    mock_get_checkpoint,
    mock_start_attempt,
    mock_save_records,
    mock_update_status,
    mock_sleep
):
    mock_get_checkpoint.return_value = {
        "job_id": "test_job_003",
        "batch_number": 1,
        "status": BatchStatus.PENDING.value,
        "attempt_count": 0,
    }

    mock_start_attempt.side_effect = [1, 2, 3]

    mock_save_records.side_effect = [
        AutoReconnect("Temporary MongoDB failure"),
        AutoReconnect("Temporary MongoDB failure"),
        AutoReconnect("Temporary MongoDB failure"),
    ]

    with pytest.raises(AutoReconnect):
        process_batch(
            job_id="test_job_003",
            batch_number=1,
            outcomes=[(create_record(1), None), (create_record(2), None)],
        )

    assert mock_start_attempt.call_count == 3
    assert mock_save_records.call_count == 3

    mock_update_status.assert_not_called()

@patch("app.processing.batch_coordinator.update_checkpoint_status")
@patch("app.processing.batch_coordinator.save_evaluation_records")
@patch("app.processing.batch_coordinator.start_batch_attempt")
@patch("app.processing.batch_coordinator.get_checkpoint")
def test_process_batch_resumes_from_existing_attempt_count(
    mock_get_checkpoint,
    mock_start_attempt,
    mock_save_records,
    mock_update_status,
):
    mock_get_checkpoint.return_value = {
        "job_id": "test_job_004",
        "batch_number": 1,
        "status": BatchStatus.PROCESSING.value,
        "attempt_count": 2,
    }

    mock_start_attempt.return_value = 3

    mock_save_records.return_value = {
        "inserted_count": 2,
        "matched_count": 0,
    }

    result = process_batch(
        job_id="test_job_004",
        batch_number=1,
        outcomes=[(create_record(1), None), (create_record(2), None)],
    )

    assert result["status"] == BatchStatus.COMPLETED.value
    assert result["attempt_count"] == 3

    mock_start_attempt.assert_called_once_with(
        "test_job_004",
        1,
    )

    mock_save_records.assert_called_once()

    mock_update_status.assert_called_once_with(
        job_id="test_job_004",
        batch_number=1,
        status=BatchStatus.COMPLETED,
        processed_records=2,
        valid_records=2,
        rejected_records=0,
        duplicate_records=0
    )

@patch("app.processing.batch_coordinator.update_checkpoint_status")
@patch("app.processing.batch_coordinator.save_evaluation_records")
@patch("app.processing.batch_coordinator.start_batch_attempt")
@patch("app.processing.batch_coordinator.get_checkpoint")
@patch("app.processing.batch_coordinator.save_rejected_records")
def test_process_batch_recovers_after_final_attempt(
    mock_save_rejected,
    mock_get_checkpoint,
    mock_start_attempt,
    mock_save_records,
    mock_update_status
):
    mock_get_checkpoint.return_value = {
        "job_id": "test_job_005",
        "batch_number": 1,
        "status": BatchStatus.PROCESSING.value,
        "attempt_count": MAX_RETRIES,
    }

    mock_save_records.return_value = {
        "inserted_count": 0,
        "matched_count": 2,
    }

    mock_save_rejected.return_value = {
        "inserted_count": 0,
        "matched_count": 0,
    }

    result = process_batch(
        job_id="test_job_005",
        batch_number=1,
        outcomes=[(create_record(1), None), (create_record(2), None)],
    )

    assert result["status"] == BatchStatus.COMPLETED.value
    assert result["attempt_count"] == 3
    assert result["recovered"] is True
    assert result["valid_inserted_count"] == 0
    assert result["rejected_inserted_count"] == 0

    mock_start_attempt.assert_not_called()
    mock_save_records.assert_called_once()

    mock_update_status.assert_called_once_with(
        job_id="test_job_005",
        batch_number=1,
        status=BatchStatus.COMPLETED,
        processed_records=2,
        valid_records=2,
        rejected_records=0,
        duplicate_records=0
    )

@patch("app.processing.batch_coordinator.update_checkpoint_status")
@patch("app.processing.batch_coordinator.save_evaluation_records")
@patch("app.processing.batch_coordinator.start_batch_attempt")
@patch("app.processing.batch_coordinator.get_checkpoint")
def test_process_batch_skips_completed_batch(
    mock_get_checkpoint,
    mock_start_attempt,
    mock_save_records,
    mock_update_status,
):
    mock_get_checkpoint.return_value = {
        "job_id": "test_job_006",
        "batch_number": 1,
        "status": BatchStatus.COMPLETED.value,
        "attempt_count": 2,
    }

    result = process_batch(
        job_id="test_job_006",
        batch_number=1,
        outcomes=[(create_record(1), None), (create_record(2), None)],
    )

    assert result["status"] == BatchStatus.COMPLETED.value
    assert result["attempt_count"] == 2

    mock_start_attempt.assert_not_called()
    mock_save_records.assert_not_called()
    mock_update_status.assert_not_called()

@patch("app.processing.batch_coordinator.update_checkpoint_status")
@patch("app.processing.batch_coordinator.save_evaluation_records")
@patch("app.processing.batch_coordinator.start_batch_attempt")
@patch("app.processing.batch_coordinator.get_checkpoint")
def test_process_batch_rejects_permanently_failed_batch(
    mock_get_checkpoint,
    mock_start_attempt,
    mock_save_records,
    mock_update_status,
):
    mock_get_checkpoint.return_value = {
        "job_id": "test_job_007",
        "batch_number": 1,
        "status": BatchStatus.FAILED.value,
        "attempt_count": 3,
    }

    with pytest.raises(
        RuntimeError,
        match="Batch has permanently failed",
    ):
        process_batch(
            job_id="test_job_007",
            batch_number=1,
            outcomes=[(create_record(1), None), (create_record(2), None)],
        )

    mock_start_attempt.assert_not_called()
    mock_save_records.assert_not_called()
    mock_update_status.assert_not_called()

@patch("app.processing.batch_coordinator.time.sleep")
@patch("app.processing.batch_coordinator.update_checkpoint_status")
@patch("app.processing.batch_coordinator.save_evaluation_records")
@patch("app.processing.batch_coordinator.start_batch_attempt")
@patch("app.processing.batch_coordinator.get_checkpoint")
def test_recovery_keeps_processing_status_on_temporary_failure(
    mock_get_checkpoint,
    mock_start_attempt,
    mock_save_records,
    mock_update_status,
    mock_sleep
):
    mock_get_checkpoint.return_value = {
        "job_id": "test_job_008",
        "batch_number": 1,
        "status": BatchStatus.PROCESSING.value,
        "attempt_count": 3,
    }
    

    mock_save_records.side_effect = AutoReconnect(
        "Temporary MongoDB failure"
    )

    with pytest.raises(AutoReconnect):
        process_batch(
            job_id="test_job_008",
            batch_number=1,
            outcomes=[(create_record(1), None), (create_record(2), None)],
        )

    mock_start_attempt.assert_not_called()
    mock_save_records.assert_called_once()
    mock_update_status.assert_not_called()
    mock_sleep.assert_not_called()

@patch("app.processing.batch_coordinator.get_checkpoint")
def test_process_batch_raises_error_for_missing_checkpoint(
    mock_get_checkpoint,
):
    mock_get_checkpoint.return_value = None

    with pytest.raises(
        ValueError,
        match="Checkpoint not found",
    ):
        process_batch(
            job_id="test_job_009",
            batch_number=1,
            outcomes=["record_1"],
        )

