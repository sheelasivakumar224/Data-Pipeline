import json
import random
from pathlib import Path

RANDOM_SEED = 42
rng = random.Random(RANDOM_SEED)

TOTAL_RECORDS = 10_000
VALID_RECORDS = 8_500

SCHEMA_INVALID_RECORDS = 1_000
MALFORMED_JSON_RECORDS = 500

UNIQUE_VALID_RECORDS = 8_300
EXACT_DUPLICATE_RECORDS = 100
CONFLICTING_DUPLICATE_RECORDS = 100

INVALID_PER_CATEGORY = 250

TOPICS = [
    "Science",
    "Python",
    "SQL",
    "APIs and backend development",
    "Space"
]

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

RAW_DATASET_PATH = (PROJECT_ROOT / "datasets" / "raw" / "evaluation_dataset.jsonl")

GROUND_TRUTH_PATH = (PROJECT_ROOT / "reports" / "dataset_ground_truth.json")

EVALUATOR_LABELS = ["good", "partial", "bad"]
MODEL_NAMES = ["model_a", "model_b", "model_c"]
MODEL_VERSIONS = ["v1", "v2", "v3"]


TOPIC_TEMPLATES = {
    "Science": [
        {
            "prompt": "What is photosynthesis?",
            "response": "Photosynthesis is the process by which plants convert light into chemical energy.",
            "reference": "Plants use sunlight to convert carbon dioxide and water into glucose and oxygen."
        },
        {
            "prompt": "What is gravity?",
            "response": "Gravity is the force of attraction between objects with mass.",
            "reference": "Gravity is an attractive force between masses."
        }
    ],

    "Python": [
        {
            "prompt": "What is a Python dictionary?",
            "response": "A dictionary stores data as key-value pairs.",
            "reference": "Python dictionaries are mutable collections of key-value pairs."
        },
        {
            "prompt": "What is a Python function?",
            "response": "A function is a reusable block of code designed to perform a task.",
            "reference": "Functions organize reusable logic and can accept parameters and return values."
        }
    ],

    "SQL": [
        {
            "prompt": "What is a SQL JOIN?",
            "response": "A JOIN combines rows from multiple tables using a related column.",
            "reference": "SQL JOINs retrieve related data from two or more tables."
        },
        {
            "prompt": "What is a primary key?",
            "response": "A primary key uniquely identifies each row in a table.",
            "reference": "A primary key enforces unique identification of table records."
        }
    ],

    "APIs and backend development": [
        {
            "prompt": "What is a REST API?",
            "response": "A REST API allows applications to communicate using HTTP methods.",
            "reference": "REST APIs expose resources through a stateless interface, commonly using HTTP."
        },
        {
            "prompt": "What is middleware?",
            "response": "Middleware processes requests or responses between different stages of an application.",
            "reference": "Middleware components execute during the request-response processing pipeline."
        }
    ],

    "Space": [
        {
            "prompt": "What is a black hole?",
            "response": "A black hole is a region of space with gravity so strong that light cannot escape.",
            "reference": "A black hole is a region where gravity prevents anything, including light, from escaping."
        },
        {
            "prompt": "What is the Milky Way?",
            "response": "The Milky Way is the galaxy that contains our Solar System.",
            "reference": "The Solar System is located within the Milky Way galaxy."
        }
    ]
}

def generate_valid_record(index: int) -> dict:
    topic = rng.choice(TOPICS)
    template = rng.choice(TOPIC_TEMPLATES[topic])

    reference = template["reference"]

    if rng.random() < 0.2:
        reference = None

    record = {
        "sample_id": f"eval_{index:05d}",
        "prompt": template["prompt"],
        "response": template["response"],
        "reference": reference,
        "evaluator_label": rng.choice(EVALUATOR_LABELS),
        "model_name": rng.choice(MODEL_NAMES),
        "model_version": rng.choice(MODEL_VERSIONS)
    }

    return record

def generate_unique_records() -> list[dict]:
    records = []

    for index in range(1, UNIQUE_VALID_RECORDS + 1):
        record = generate_valid_record(index)
        records.append(record)

    return records

def generate_exact_duplicates(records: list[dict]) -> list[dict]:
    duplicates = []

    for _ in range(EXACT_DUPLICATE_RECORDS):
        original = rng.choice(records)
        duplicates.append(original.copy())

    return duplicates

def generate_conflicting_duplicates(records: list[dict]) -> list[dict]:
    conflicts = []

    for _ in range(CONFLICTING_DUPLICATE_RECORDS):
        original = rng.choice(records)
        conflicting_record = original.copy()
        available_labels = [label for label in EVALUATOR_LABELS if label != original["evaluator_label"]]
        conflicting_record["evaluator_label"] = rng.choice(available_labels)
        conflicts.append(conflicting_record)

    return conflicts

def generate_missing_field_record(index: int) -> dict:
    record = generate_valid_record(index)
    record.pop("model_version")
    return record

def generate_wrong_type_record(index: int) -> dict:
    record = generate_valid_record(index)
    record["prompt"] = 12345
    return record

def generate_invalid_label_record(index: int) -> dict:
    record = generate_valid_record(index)
    record["evaluator_label"] = "excellent"
    return record

def generate_empty_field_record(index: int) -> dict:
    record = generate_valid_record(index)
    record["prompt"] = ""
    return record

def generate_schema_invalid_records() -> list[dict]:
    records = []

    for index in range(INVALID_PER_CATEGORY):
        records.append(generate_missing_field_record(9001 + index))

    for index in range(INVALID_PER_CATEGORY):
        records.append(generate_wrong_type_record(9251 + index))

    for index in range(INVALID_PER_CATEGORY):
        records.append(generate_invalid_label_record(9501 + index))

    for index in range(INVALID_PER_CATEGORY):
        records.append(generate_empty_field_record(9751 + index))

    rng.shuffle(records)

    return records

MALFORMED_JSON_TEMPLATES = [
    '{"sample_id": "eval_001", "prompt": "What is Python?"',

    '{"sample_id": "eval_002", "prompt": "What is SQL",}',

    '{"sample_id": "eval_003", "prompt": "What is an API", "response": }',

    '{"sample_id": "eval_004", "prompt": "What is AI" "response": "Artificial Intelligence"}',

    '{"sample_id": "eval_005", "prompt": "Unclosed string}'
]

def generate_malformed_json_records() -> list[str]:
    records = []

    for _ in range(MALFORMED_JSON_RECORDS):
        malformed_record = rng.choice(MALFORMED_JSON_TEMPLATES)
        records.append(malformed_record)

    return records

def generate_dataset() -> tuple[list[dict], list[str]]:
    unique_records = generate_unique_records()
    exact_duplicates = generate_exact_duplicates(unique_records)
    conflicting_duplicates = generate_conflicting_duplicates(unique_records)

    schema_invalid_records = generate_schema_invalid_records()
    malformed_records = generate_malformed_json_records()

    valid_records = (unique_records + exact_duplicates + conflicting_duplicates)

    return valid_records + schema_invalid_records, malformed_records

def write_dataset(
    parseable_records: list[dict],
    malformed_records: list[str]
) -> None:

    RAW_DATASET_PATH.parent.mkdir(parents=True, exist_ok=True)

    with RAW_DATASET_PATH.open("w", encoding="utf-8") as file:
        for record in parseable_records:
            file.write(json.dumps(record) + "\n")
        for record in malformed_records:
            file.write(record + "\n")

def generate_ground_truth() -> dict:
    return {
        "dataset_name": "evaluation_dataset",
        "random_seed": RANDOM_SEED,
        "total_records": TOTAL_RECORDS,

        "record_distribution": {
            "unique_valid_records": UNIQUE_VALID_RECORDS,
            "exact_duplicates": EXACT_DUPLICATE_RECORDS,
            "conflicting_duplicates": CONFLICTING_DUPLICATE_RECORDS,
            "schema_invalid_records": SCHEMA_INVALID_RECORDS,
            "malformed_json_records": MALFORMED_JSON_RECORDS
        },

        "schema_invalid_distribution": {
            "missing_required_field": INVALID_PER_CATEGORY,
            "wrong_data_type": INVALID_PER_CATEGORY,
            "invalid_evaluator_label": INVALID_PER_CATEGORY,
            "empty_required_field": INVALID_PER_CATEGORY
        }
    }

def write_ground_truth(ground_truth: dict) -> None:
    GROUND_TRUTH_PATH.parent.mkdir(parents=True, exist_ok=True)

    with GROUND_TRUTH_PATH.open("w", encoding="utf-8") as file:
        json.dump(ground_truth, file, indent=4)

if __name__ == "__main__":
    parseable_records, malformed_records = generate_dataset()

    write_dataset(parseable_records, malformed_records)

    ground_truth = generate_ground_truth()
    write_ground_truth(ground_truth)

    print("Dataset generated successfully!")
    print("Ground-truth report generated successfully!")
    print("Dataset path:", RAW_DATASET_PATH)
    print("Ground-truth path:", GROUND_TRUTH_PATH)