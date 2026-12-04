from pydantic import ValidationError

from app.schemas.evaluation_record import EvaluationRecord


def validate_record(record: dict) -> tuple[EvaluationRecord | None, list[str]]:
    try:
        validated_record = EvaluationRecord.model_validate(record)
        return validated_record, []

    except ValidationError as error:
        errors = []

        for issue in error.errors():
            field = ".".join(str(part) for part in issue["loc"])
            message = issue["msg"]

            errors.append(f"{field}: {message}")

        return None, errors