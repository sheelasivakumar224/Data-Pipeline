from pathlib import Path
from app.ingestion.file_reader import read_jsonl

file_path = Path("datasets/raw/evaluation_dataset.jsonl")

total_records = 0
parsed_records = 0
malformed_records = 0

for line_number, record, error in read_jsonl(file_path):
    total_records += 1

    if error:
        malformed_records += 1
    else:
        parsed_records += 1

print("Total lines:", total_records)
print("Successfully parsed:", parsed_records)
print("Malformed JSON:", malformed_records)