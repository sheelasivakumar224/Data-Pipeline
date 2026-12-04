from app.database.connection import connect_to_database, get_database, close_database_connection

from app.repositories.evaluation_record_repository import get_evaluation_record_collection, save_evaluation_records

from app.schemas.evaluation_record import EvaluationRecord

import pytest

def test_evaluation_record_unique_index():
    connect_to_database()

    try:
        collection = get_evaluation_record_collection()
        indexes = list(collection.list_indexes())

        unique_index = next(
            index
            for index in indexes
            if index["name"] == "unique_dataset_sample"
        )

        assert unique_index["unique"] is True
        assert unique_index["key"] == {
            "dataset_id": 1,
            "sample_id": 1,
        }
    finally:
        close_database_connection()

def test_save_evaluation_records_is_idempotent(test_database):
    dataset_id = "test_dataset_idempotency"

    collection = get_evaluation_record_collection()

    records = [
        EvaluationRecord(
            dataset_id=dataset_id,
            sample_id="sample_001",
            prompt="What is Python?",
            response="Python is a programming language.",
            reference=None,
            evaluator_label="good",
            model_name="model_a",
            model_version="v1",
        ),
        EvaluationRecord(
            dataset_id=dataset_id,
            sample_id="sample_002",
            prompt="What is SQL?",
            response="SQL is used to query databases.",
            reference=None,
            evaluator_label="good",
            model_name="model_a",
            model_version="v1",
        ),
    ]

    first_result = save_evaluation_records(records)

    assert first_result["inserted_count"] == 2
    assert first_result["matched_count"] == 0

    second_result = save_evaluation_records(records)

    assert second_result["inserted_count"] == 0
    assert second_result["matched_count"] == 2

    stored_count = collection.count_documents(
        {"dataset_id": dataset_id}
    )

    assert stored_count == 2
    
def test_save_evaluation_records_rejects_conflicting_record(test_database):
    dataset_id = "test_dataset_conflict"

    collection = get_evaluation_record_collection()

    original_record = EvaluationRecord(
        dataset_id=dataset_id,
        sample_id="sample_001",
        prompt="What is Python?",
        response="Python is a programming language.",
        reference=None,
        evaluator_label="good",
        model_name="model_a",
        model_version="v1",
    )

    conflicting_record = EvaluationRecord(
        dataset_id=dataset_id,
        sample_id="sample_001",
        prompt="What is Python?",
        response="Python is a database.",
        reference=None,
        evaluator_label="bad",
        model_name="model_a",
        model_version="v1",
    )

    save_evaluation_records([original_record])

    with pytest.raises(ValueError, match="Conflicting record detected"):
        save_evaluation_records([conflicting_record])

    assert collection.count_documents(
        {"dataset_id": dataset_id}
    ) == 1