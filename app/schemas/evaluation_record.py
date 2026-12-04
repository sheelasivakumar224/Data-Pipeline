from pydantic import BaseModel, Field, ConfigDict
from uuid import uuid4

from app.schemas.enums import EvaluatorLabel

class EvaluationRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")
    record_id: str = Field(default_factory=lambda: str(uuid4()), min_length=1)
    dataset_id: str = Field(min_length=1)
    sample_id: str = Field(min_length=1)
    prompt: str = Field(min_length=1)
    response: str = Field(min_length=1)
    reference: str | None = None
    evaluator_label: EvaluatorLabel
    model_name: str = Field(min_length=1)
    model_version: str = Field(min_length=1)
