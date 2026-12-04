import json
from itertools import islice
from pathlib import Path

file_path = Path("datasets/raw/evaluation_dataset.jsonl")

with file_path.open("r", encoding="utf-8") as file:
    records = [
        json.loads(line)
        for line in islice(file, 8500)
    ]

original_records = records[:8300]
exact_duplicates = records[8300:8400]
conflicting_duplicates = records[8400:8500]

original_ids = {
    record["sample_id"]
    for record in original_records
}

exact_missing = [
    record["sample_id"]
    for record in exact_duplicates
    if record["sample_id"] not in original_ids
]

conflict_missing = [
    record["sample_id"]
    for record in conflicting_duplicates
    if record["sample_id"] not in original_ids
]

print("Original records:", len(original_records))
print("Exact duplicates:", len(exact_duplicates))
print("Conflicting duplicates:", len(conflicting_duplicates))

print("Exact duplicates without originals:", len(exact_missing))
print("Conflicts without originals:", len(conflict_missing))

print("Missing exact duplicate IDs:", exact_missing[:10])