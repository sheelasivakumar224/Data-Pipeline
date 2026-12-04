from app.schemas.evaluation_record import EvaluationRecord
from app.integrity.deduplicator import classify_record

def create_record(label="good"):
    return EvaluationRecord(
        dataset_id="dataset_001",
        sample_id="eval_001",
        prompt="What is Python?",
        response="Python is a programming language.",
        reference="Python is a high-level programming language.",
        evaluator_label=label,
        model_name="model_a",
        model_version="v1"
    )

def test_new_record():
    seen_records = {}

    result = classify_record(
        create_record(),
        seen_records
    )

    assert result == "new"

def test_exact_duplicate():
    seen_records = {}

    original = create_record()
    duplicate = create_record()

    classify_record(original, seen_records)

    result = classify_record(duplicate, seen_records)

    assert result == "exact_duplicate"

def test_conflicting_duplicate():
    seen_records = {}

    original = create_record(label="good")
    conflict = create_record(label="bad")

    classify_record(original, seen_records)

    result = classify_record(conflict, seen_records)

    assert result == "conflicting_duplicate"

def test_same_sample_id_in_different_datasets():
    seen_records = {}

    first_record = create_record()
    second_record = create_record()

    second_record.dataset_id = "dataset_002"

    first_result = classify_record(first_record, seen_records)
    second_result = classify_record(second_record, seen_records)

    assert first_result == "new"
    assert second_result == "new"
