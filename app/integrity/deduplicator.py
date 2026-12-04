from app.schemas.evaluation_record import EvaluationRecord

COMPARISON_FIELDS = (
    "prompt",
    "response",
    "reference",
    "evaluator_label",
    "model_name",
    "model_version"
)

def classify_record(
        record: EvaluationRecord,
        seen_records: dict[tuple[str, str], EvaluationRecord]
) -> str:

    record_key = (record.dataset_id, record.sample_id)

    existing_record = seen_records.get(record_key)

    if existing_record is None:
        seen_records[record_key] = record
        return "new"

    is_identical = all(getattr(record, field) == getattr(existing_record, field) for field in COMPARISON_FIELDS)

    if is_identical:
        return "exact_duplicate"
    return "conflicting_duplicate"