from app.repositories.rejected_record_repository import (
    get_rejected_record_collection,
    save_rejected_records,
)

from app.schemas.rejected_record import RejectedRecord


def create_rejected_record(record_number):
    return RejectedRecord(
        dataset_id="dataset_001",
        job_id="job_001",
        record_number=record_number,
        raw_data={
            "sample_id": f"sample_{record_number}",
            "prompt": "",
        },
        rejection_reasons=["prompt: String should have at least 1 character"],
    )


def test_save_rejected_record(test_database):
    record = create_rejected_record(1)

    result = save_rejected_records([record])

    assert result["inserted_count"] == 1
    assert result["matched_count"] == 0

    collection = get_rejected_record_collection()

    stored_record = collection.find_one({
        "job_id": "job_001",
        "record_number": 1,
    })

    assert stored_record is not None
    assert stored_record["dataset_id"] == "dataset_001"


def test_save_rejected_records_is_idempotent(test_database):
    records = [
        create_rejected_record(1),
        create_rejected_record(2),
    ]

    first_result = save_rejected_records(records)

    assert first_result["inserted_count"] == 2

    second_result = save_rejected_records(records)

    assert second_result["inserted_count"] == 0
    assert second_result["matched_count"] == 2

    collection = get_rejected_record_collection()

    assert collection.count_documents({"job_id": "job_001"}) == 2


def test_save_multiple_rejected_records(test_database):
    records = [
        create_rejected_record(i)
        for i in range(1, 101)
    ]

    result = save_rejected_records(records)

    assert result["inserted_count"] == 100
    assert result["matched_count"] == 0

    collection = get_rejected_record_collection()

    assert collection.count_documents({"job_id": "job_001"}) == 100