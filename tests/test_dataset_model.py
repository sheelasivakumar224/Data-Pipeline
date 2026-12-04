from app.schemas.dataset import Dataset

dataset = Dataset(
    file_name="test_evals.jsonl", 
    file_path="datasets/raw/test_evals.jsonl", checksum="a" * 64, 
    file_size=2048)

print(dataset.model_dump())
print("Dataset model works!")