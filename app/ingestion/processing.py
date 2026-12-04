from pathlib import Path
from typing import Iterator

from app.ingestion.file_reader import read_jsonl
from app.validation.validator import validate_record

from app.schemas.evaluation_record import EvaluationRecord
from app.schemas.rejected_record import RejectedRecord

from app.integrity.deduplicator import classify_record

def process_dataset(file_path: Path, dataset_id: str, job_id: str) -> Iterator[tuple[EvaluationRecord | None, RejectedRecord | None]]:
    seen_records = {}
    for line_number, record, error in read_jsonl(file_path):
        if error is not None:
            rejected_record = RejectedRecord(
                dataset_id=dataset_id,
                job_id=job_id,
                record_number=line_number,
                raw_data=record,
                rejection_reasons=[f"Malformed JSON: {error}"]
            )
            yield None, rejected_record
            continue

        record["dataset_id"] = dataset_id
        validated_record, errors = validate_record(record)

        if validated_record is None:
            yield None, RejectedRecord(
                dataset_id=dataset_id, 
                job_id=job_id,
                record_number=line_number,
                raw_data=record,
                rejection_reasons=errors)
            continue

        classification = classify_record(validated_record, seen_records)

        if classification == "new":
            yield validated_record, None
        elif classification == "exact_duplicate":
            yield None, None
        else:
            yield None, RejectedRecord(
                dataset_id=dataset_id, 
                job_id=job_id,
                record_number=line_number,
                raw_data=record,
                rejection_reasons=["Conflicting duplicate sample_id"]
            )