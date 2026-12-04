from app.schemas.job import IngestionJob
from app.schemas.enums import JobStatus

job = IngestionJob(dataset_id = "dataset_001")

print(job.model_dump())

assert job.status == JobStatus.PENDING
assert job.total_records is None
assert job.processed_records == 0

print("IngestionJob model works!")