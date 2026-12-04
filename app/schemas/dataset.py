from datetime import datetime, timezone
from uuid import uuid4

from pydantic import BaseModel, Field, ConfigDict

class Dataset(BaseModel):
    model_config = ConfigDict(extra="forbid")
    dataset_id: str = Field(default_factory=lambda: str(uuid4()), min_length=1)
    file_name: str = Field(min_length=1)
    file_path: str = Field(min_length=1)
    checksum: str = Field(min_length=64, max_length=64, pattern = r"^[a-fA-F0-9]{64}$")
    file_size: int = Field(ge=0)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))