from app.schemas.rejected_record import RejectedRecord


# Scenario A: Valid JSON, but invalid evaluation record
record_a = RejectedRecord(
    dataset_id="dataset_001",
    job_id="job_001",
    record_number=0,
    raw_data={
        "sample_id": "eval_001",
        "prompt": "",
        "evaluator_label": "good"
    },
    rejection_reasons=[
        "prompt cannot be empty"
    ]
)

print("Scenario A passed")


# Scenario B: Malformed JSON preserved as raw text
record_b = RejectedRecord(
    dataset_id="dataset_001",
    job_id="job_001",
    record_number=1,
    raw_data='{"sample_id": "eval_002", "prompt":',
    rejection_reasons=[
        "Malformed JSON"
    ]
)

print("Scenario B passed")
