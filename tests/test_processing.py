from pathlib import Path

from app.ingestion.processing import process_dataset

DATASET_PATH = Path("datasets/raw/evaluation_dataset.jsonl")

def test_process_dataset_counts():
    valid_count = 0
    rejected_count = 0

    rejection_categories = {
        "malformed_json": 0,
        "conflicting_duplicate": 0,
        "schema_invalid": 0,
    }

    for valid_record, rejected_record in process_dataset(
        file_path=DATASET_PATH,
        dataset_id="dataset_001",
        job_id="job_001"
    ):
        if valid_record is not None:
            valid_count += 1

        if rejected_record is not None:
            rejected_count += 1

            reason = rejected_record.rejection_reasons[0]

            if reason.startswith("Malformed JSON:"):
                rejection_categories["malformed_json"] += 1
            elif reason == "Conflicting duplicate sample_id":
                rejection_categories["conflicting_duplicate"] += 1
            else:
                rejection_categories["schema_invalid"] += 1

    assert valid_count == 8300
    assert rejected_count == 1600

    assert rejection_categories == {
        "malformed_json": 500,
        "conflicting_duplicate": 100,
        "schema_invalid": 1000,
    }



