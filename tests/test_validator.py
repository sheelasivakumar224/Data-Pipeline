from app.validation.validator import validate_record


valid_record = {
    "dataset_id": "dataset_001",
    "sample_id": "eval_001",
    "prompt": "What is Python?",
    "response": "Python is a programming language.",
    "reference": "Python is a high-level programming language.",
    "evaluator_label": "good",
    "model_name": "model_a",
    "model_version": "v1"
}

invalid_record = {
    "dataset_id": "dataset_001",
    "sample_id": "eval_002",
    "prompt": 12345,
    "response": "Python is a programming language.",
    "evaluator_label": "excellent",
    "model_name": "model_a",
    "model_version": "v1"
}


validated, errors = validate_record(valid_record)
print("Valid record:", validated is not None)
print("Errors:", errors)

validated, errors = validate_record(invalid_record)
print("\nInvalid record:", validated is None)
print("Errors:", errors)