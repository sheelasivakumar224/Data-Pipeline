from collections.abc import Iterator

from app.schemas.evaluation_record import EvaluationRecord
from app.schemas.rejected_record import RejectedRecord

def create_batches(
    records: Iterator[tuple[EvaluationRecord| None, RejectedRecord|None]],
    batch_size: int = 500
) -> Iterator[list[tuple[EvaluationRecord | None, RejectedRecord | None]]]:
    if batch_size <= 0:
        raise ValueError("batch_size must be greater than zero")

    batch = []

    for outcome in records:
        batch.append(outcome)

        if len(batch) == batch_size:
            yield batch
            batch = []
    # For the final incomplete batch        
    if batch:
        yield batch