
import pytest
from pathlib import Path

from app.processing.batch_processor import create_batches
from app.schemas.evaluation_record import EvaluationRecord

from app.ingestion.processing import process_dataset

def create_record(index):
    return EvaluationRecord(
        dataset_id="dataset_001",
        sample_id=f"eval_{index}",
        prompt=f"Question {index}",
        response=f"Answer {index}",
        reference=None,
        evaluator_label="good",
        model_name="model_a",
        model_version="v1"
    )


def test_exact_batch_division():
    records = (
        (create_record(i), None)
        for i in range(1000)
    )

    batches = list(create_batches(records, batch_size=500))

    assert len(batches) == 2
    assert [len(batch) for batch in batches] == [500, 500]


def test_incomplete_final_batch():
    records = (
        (create_record(i), None)
        for i in range(1200)
    )

    batches = list(create_batches(records, batch_size=500))

    assert len(batches) == 3
    assert [len(batch) for batch in batches] == [500, 500, 200]


@pytest.mark.parametrize("batch_size", [0, -1])
def test_invalid_batch_size(batch_size):
    records = iter([])

    with pytest.raises(ValueError):
        list(create_batches(records, batch_size=batch_size))

def test_batch_processing_with_real_dataset():
    dataset_path = Path("datasets/raw/evaluation_dataset.jsonl")

    records = process_dataset(
        file_path=dataset_path,
        dataset_id="dataset_001",
        job_id="job_001",
    )

    batches = list(
        create_batches(records, batch_size=500)
    )

    batch_sizes = [len(batch) for batch in batches]

    assert len(batches) == 20
    assert batch_sizes == [500] * 20
    assert sum(batch_sizes) == 10000