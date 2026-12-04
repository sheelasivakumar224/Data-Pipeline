from pydantic import ValidationError

from app.schemas.evaluation_record import EvaluationRecord

record = EvaluationRecord(
    dataset_id="dataset_001",
    sample_id="sample_001",
    prompt="What is Python?",
    response="Python is a programming language.",
    reference="Python is a high-level programming language.",
    evaluator_label="good",
    model_name="model_a",
    model_version="v1")

assert record.reference is not None
print("Scenario A passed")

record_without_reference = EvaluationRecord(
    dataset_id="dataset_001",
    sample_id="sample_002",
    prompt="What is AI?",
    response="AI enables machines to perform tasks.",
    evaluator_label="partial",
    model_name="model_a",
    model_version="v1"
)

assert record_without_reference.reference is None
print("Scenario B passed")

try:
    EvaluationRecord(
        dataset_id="dataset_001",
        sample_id="sample_003",
        prompt="What is Python?",
        response="Python is a language.",
        evaluator_label="excellent",
        model_name="model_a",
        model_version="v1"
    )
except ValidationError:
    print("Scenario C passed: Invalid label rejected")
