from app.repositories.dataset_repository import create_dataset, get_dataset

from app.schemas.dataset import Dataset

def test_create_and_retrieve_dataset(test_database):
    dataset = Dataset(
        file_name="evaluation_dataset.jsonl",
        file_path="datasets/raw/evaluation_dataset.jsonl",
        checksum="a"*64,
        file_size=1024
    )
    created_dataset = create_dataset(dataset)
    stored_dataset = get_dataset(created_dataset.dataset_id)

    assert stored_dataset is not None
    assert stored_dataset["dataset_id"] == created_dataset.dataset_id
    assert stored_dataset["file_name"] == "evaluation_dataset.jsonl"
    assert stored_dataset["checksum"] == "a" * 64
    assert stored_dataset["file_size"] == 1024
